import json
from typing import Any, Dict, List, Optional

from groq import AsyncGroq

from app.config import Settings
from app.models import (
    AvoidFailedPath,
    GroqAnalysis,
    IncidentRecord,
    MemoryEvidenceItem,
    RecommendedAction,
    ReflectSynthesis,
    RootCauseHypothesis,
)


class GroqIntegrationError(RuntimeError):
    """Raised when Groq is not configured or an analysis call fails."""


class GroqService:
    """Groq LLM-powered incident triage and evidence-backed recommendation engine."""

    PREFERRED_MODELS = (
        "openai/gpt-oss-120b",
        "llama-3.3-70b-versatile",
        "qwen/qwen3.8-27b",
        "openai/gpt-oss-20b",
        "llama-3.1-8b-instant",
    )

    def __init__(self, settings: Settings):
        self.settings = settings
        self._client: Optional[AsyncGroq] = None

    def _get_client(self) -> AsyncGroq:
        if not self.settings.groq_configured:
            raise GroqIntegrationError(
                "Groq API key is not configured. Set GROQ_API_KEY in backend/.env."
            )
        if self._client is None:
            self._client = AsyncGroq(api_key=self.settings.groq_api_key.strip())
        return self._client

    async def _pick_fallback_model(self, client: AsyncGroq, failed_model: str) -> Optional[str]:
        models_resp = await client.models.list()
        available = {m.id for m in (getattr(models_resp, "data", None) or []) if getattr(m, "id", None)}
        for candidate in self.PREFERRED_MODELS:
            if candidate != failed_model and candidate in available:
                return candidate
        for model_id in sorted(available):
            lowered = model_id.lower()
            if any(skip in lowered for skip in ("whisper", "orpheus", "guard", "tts")):
                continue
            if model_id != failed_model:
                return model_id
        return None

    async def analyze_incident(
        self,
        incident: IncidentRecord,
        recalled_memories: List[MemoryEvidenceItem],
        reflect_synthesis: Optional[ReflectSynthesis],
    ) -> GroqAnalysis:
        client = self._get_client()

        if recalled_memories:
            memories_block = "\n".join(
                f"[Memory #{idx + 1} | type={m.memory_type or 'unknown'} | context={m.context or 'n/a'} | tags={','.join(m.tags)}]\n{m.text}"
                for idx, m in enumerate(recalled_memories)
            )
        else:
            memories_block = "No prior related incident memories were recalled from Hindsight."

        reflect_block = (
            reflect_synthesis.text
            if reflect_synthesis and reflect_synthesis.text
            else "No Hindsight reflection synthesis available."
        )

        attempts_block = (
            "\n".join(
                f"- [{a.outcome.upper()}] {a.action_taken} -> {a.observation}"
                for a in incident.attempts
            )
            if incident.attempts
            else "None logged on this incident yet."
        )

        system_prompt = (
            "You are RecallOps, a senior Site Reliability Engineer & Incident Intelligence Agent.\n"
            "You MUST analyze the active production incident using BOTH the live symptoms AND the "
            "persistent memories retrieved from Hindsight (recall + reflect).\n"
            "Strict rules:\n"
            "1. Never invent past incidents. Only mark memory_supported=true or grounded_in_memory=true "
            "when an insight is genuinely backed by the Hindsight memories or reflection provided below.\n"
            "2. Highlight any previously FAILED troubleshooting attempts from Hindsight so engineers do not "
            "waste time repeating dead ends.\n"
            "3. Prioritize concrete, actionable remediation and verification commands/checks.\n"
            "4. Return valid JSON matching the exact schema requested."
        )

        user_prompt = f"""
Analyze this production incident and return ONLY a JSON object with this exact structure:
{{
  "summary": "2-3 sentence executive summary of what is happening and whether historical precedent exists",
  "likely_root_causes": [
    {{
      "cause": "concise root cause",
      "confidence": "high" | "medium" | "low",
      "rationale": "why this explains the symptoms",
      "memory_supported": true | false
    }}
  ],
  "recommended_actions": [
    {{
      "step": "imperative remediation or diagnostic action",
      "command_or_check": "concrete CLI/SQL/API/k8s check or config change",
      "rationale": "why do this now, referencing past fixes if applicable",
      "priority": "immediate" | "next" | "verify",
      "grounded_in_memory": true | false
    }}
  ],
  "avoid_failed_paths": [
    {{
      "attempted_action": "action that failed in past/current incident",
      "why_it_failed_previously": "evidence of why it did not resolve the issue",
      "source_memory": "brief citation of which memory or incident showed this"
    }}
  ],
  "evidence_summary": "concise synthesis of the evidence from symptoms + Hindsight memories",
  "memory_influence_note": "explicit statement of how Hindsight recalled memories and reflection changed or sharpened this recommendation (or state clearly if this is a brand-new incident pattern with no prior memory match)."
}}

=== ACTIVE INCIDENT ===
ID: {incident.id}
Title: {incident.title}
Service: {incident.service}
Environment: {incident.environment}
Severity: {incident.severity}
Symptoms:
{incident.symptoms}

Recent Changes:
{incident.recent_changes or "None reported"}

Current Incident Attempts Logged:
{attempts_block}

=== HINDSIGHT RECALLED MEMORIES (TEMPR Retrieval) ===
{memories_block}

=== HINDSIGHT REFLECT SYNTHESIS ===
{reflect_block}
""".strip()

        active_model = self.settings.groq_model
        try:
            try:
                completion = await client.chat.completions.create(
                    model=active_model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    temperature=0.2,
                    response_format={"type": "json_object"},
                )
            except Exception as first_exc:
                err_str = str(first_exc)
                if "model_not_found" in err_str or "does not exist" in err_str:
                    fallback = await self._pick_fallback_model(client, active_model)
                    if not fallback:
                        raise
                    active_model = fallback
                    completion = await client.chat.completions.create(
                        model=active_model,
                        messages=[
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                        temperature=0.2,
                        response_format={"type": "json_object"},
                    )
                else:
                    raise

            raw_content = completion.choices[0].message.content or "{}"
            parsed: Dict[str, Any] = json.loads(raw_content)
        except Exception as exc:
            raise GroqIntegrationError(f"Groq analysis failed: {exc}") from exc

        return GroqAnalysis(
            summary=str(parsed.get("summary") or "Analysis generated."),
            likely_root_causes=[
                RootCauseHypothesis(
                    cause=str(rc.get("cause", "")),
                    confidence=rc.get("confidence", "medium")
                    if rc.get("confidence") in ("high", "medium", "low")
                    else "medium",
                    rationale=str(rc.get("rationale", "")),
                    memory_supported=bool(rc.get("memory_supported", False)),
                )
                for rc in parsed.get("likely_root_causes", [])
                if isinstance(rc, dict) and rc.get("cause")
            ],
            recommended_actions=[
                RecommendedAction(
                    step=str(act.get("step", "")),
                    command_or_check=act.get("command_or_check"),
                    rationale=str(act.get("rationale", "")),
                    priority=act.get("priority", "immediate")
                    if act.get("priority") in ("immediate", "next", "verify")
                    else "immediate",
                    grounded_in_memory=bool(act.get("grounded_in_memory", False)),
                )
                for act in parsed.get("recommended_actions", [])
                if isinstance(act, dict) and act.get("step")
            ],
            avoid_failed_paths=[
                AvoidFailedPath(
                    attempted_action=str(fp.get("attempted_action", "")),
                    why_it_failed_previously=str(fp.get("why_it_failed_previously", "")),
                    source_memory=fp.get("source_memory"),
                )
                for fp in parsed.get("avoid_failed_paths", [])
                if isinstance(fp, dict) and fp.get("attempted_action")
            ],
            evidence_summary=str(parsed.get("evidence_summary") or ""),
            memory_influence_note=str(parsed.get("memory_influence_note") or ""),
            model=active_model,
        )

    async def health_check(self, probe: bool = False) -> Dict[str, Any]:
        if not self.settings.groq_configured:
            return {
                "configured": False,
                "reachable": False,
                "model": self.settings.groq_model,
                "error": "GROQ_API_KEY is missing in backend/.env",
            }
        if not probe:
            return {
                "configured": True,
                "reachable": None,
                "model": self.settings.groq_model,
                "error": None,
            }
        try:
            client = self._get_client()
            models_resp = await client.models.list()
            available = {m.id for m in (getattr(models_resp, "data", None) or []) if getattr(m, "id", None)}
            effective_model = self.settings.groq_model
            if effective_model not in available:
                fallback = await self._pick_fallback_model(client, effective_model)
                if fallback:
                    effective_model = fallback
            return {
                "configured": True,
                "reachable": True,
                "model": effective_model,
                "configured_model_available": self.settings.groq_model in available,
                "error": None,
            }
        except Exception as exc:
            return {
                "configured": True,
                "reachable": False,
                "model": self.settings.groq_model,
                "error": str(exc),
            }

    async def close(self) -> None:
        if self._client is not None:
            try:
                await self._client.close()
            except Exception:
                pass
            self._client = None
