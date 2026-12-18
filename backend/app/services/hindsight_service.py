import asyncio
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from hindsight_client import Hindsight

from app.config import Settings
from app.models import (
    AttemptCreate,
    IncidentRecord,
    MemoryEvidenceItem,
    ReflectSynthesis,
    ResolveIncidentRequest,
)


class HindsightIntegrationError(RuntimeError):
    """Raised when Hindsight is not configured or an API call fails."""


class HindsightService:
    """Genuine Hindsight persistent memory integration (retain, recall, reflect)."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self._client: Optional[Hindsight] = None
        self._bank_initialized = False
        self._bank_lock = asyncio.Lock()

    def _ensure_configured(self) -> None:
        if not self.settings.hindsight_configured:
            raise HindsightIntegrationError(
                "Hindsight API is not configured. Set HINDSIGHT_API_KEY (and HINDSIGHT_BASE_URL) in backend/.env."
            )

    def _get_client(self) -> Hindsight:
        self._ensure_configured()
        if self._client is None:
            kwargs: Dict[str, Any] = {"base_url": self.settings.hindsight_base_url.rstrip("/")}
            if self.settings.hindsight_api_key.strip():
                kwargs["api_key"] = self.settings.hindsight_api_key.strip()
            self._client = Hindsight(**kwargs)
        return self._client

    async def ensure_bank(self) -> None:
        if self._bank_initialized:
            return
        async with self._bank_lock:
            if self._bank_initialized:
                return
            client = self._get_client()
            try:
                await client.acreate_bank(
                    bank_id=self.settings.hindsight_bank_id,
                    name="RecallOps Production Incident Intelligence",
                    mission=(
                        "Retain production incidents, symptoms, root causes, verified fixes, "
                        "and failed troubleshooting attempts so future investigations surface "
                        "evidence-backed remedies and prevent repeating dead ends."
                    ),
                    disposition={"skepticism": 4, "literalism": 4, "empathy": 3},
                )
            except Exception:
                # Some Hindsight server configurations auto-create banks on first retain
                # or reject duplicate create_bank calls; retain/recall/reflect remain authoritative.
                pass
            self._bank_initialized = True

    async def retain_incident_report(self, incident: IncidentRecord) -> Dict[str, Any]:
        """Retain a newly reported incident into Hindsight memory."""
        await self.ensure_bank()
        client = self._get_client()
        tags = self._build_tags(incident, extra=["incident_reported"])
        content = (
            f"Incident {incident.id} reported on service '{incident.service}' "
            f"in environment '{incident.environment}' with severity '{incident.severity}'.\n"
            f"Title: {incident.title}\n"
            f"Symptoms: {incident.symptoms}\n"
            f"Recent changes: {incident.recent_changes or 'None reported.'}"
        )
        try:
            res = await client.aretain(
                bank_id=self.settings.hindsight_bank_id,
                content=content,
                context=f"incident_report:{incident.service}:{incident.environment}",
                document_id=f"{incident.id}-report",
                timestamp=incident.created_at.isoformat(),
                metadata={
                    "incident_id": incident.id,
                    "service": incident.service,
                    "severity": incident.severity,
                    "event_type": "incident_reported",
                },
                tags=tags,
                retain_async=False,
            )
            return {
                "operation": "retain",
                "event_type": "incident_reported",
                "document_id": f"{incident.id}-report",
                "bank_id": self.settings.hindsight_bank_id,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "raw_response": self._safe_serialize(res),
            }
        except Exception as exc:
            raise HindsightIntegrationError(f"Hindsight aretain (incident report) failed: {exc}") from exc

    async def retain_attempt(self, incident: IncidentRecord, attempt: AttemptCreate) -> Dict[str, Any]:
        """Retain a troubleshooting attempt (especially failed attempts) so future incidents avoid dead ends."""
        await self.ensure_bank()
        client = self._get_client()
        event_tag = f"attempt_{attempt.outcome}"
        tags = self._build_tags(incident, extra=["troubleshooting_attempt", event_tag])
        outcome_label = {
            "failed": "FAILED troubleshooting attempt (did NOT resolve incident)",
            "partial": "PARTIAL troubleshooting attempt (mitigated partially, did not fully resolve)",
            "succeeded": "SUCCEEDED troubleshooting attempt (resolved symptoms)",
        }[attempt.outcome]

        content = (
            f"During incident {incident.id} ('{incident.title}') on service '{incident.service}': "
            f"{outcome_label}.\n"
            f"Action taken by {attempt.author}: {attempt.action_taken}\n"
            f"Observed result: {attempt.observation}\n"
            f"Original symptoms: {incident.symptoms}"
        )
        doc_id = f"{incident.id}-attempt-{len(incident.attempts) + 1}"
        try:
            res = await client.aretain(
                bank_id=self.settings.hindsight_bank_id,
                content=content,
                context=f"troubleshooting_attempt:{incident.service}:{attempt.outcome}",
                document_id=doc_id,
                timestamp=datetime.now(timezone.utc).isoformat(),
                metadata={
                    "incident_id": incident.id,
                    "service": incident.service,
                    "outcome": attempt.outcome,
                    "event_type": "troubleshooting_attempt",
                },
                tags=tags,
                retain_async=False,
            )
            return {
                "operation": "retain",
                "event_type": event_tag,
                "document_id": doc_id,
                "bank_id": self.settings.hindsight_bank_id,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "raw_response": self._safe_serialize(res),
            }
        except Exception as exc:
            raise HindsightIntegrationError(f"Hindsight aretain (attempt) failed: {exc}") from exc

    async def retain_resolution(
        self, incident: IncidentRecord, resolution: ResolveIncidentRequest
    ) -> Dict[str, Any]:
        """Retain the verified root cause, winning fix, and failed-attempt lessons into Hindsight."""
        await self.ensure_bank()
        client = self._get_client()
        tags = self._build_tags(incident, extra=["incident_resolved", "verified_fix", "postmortem"])

        failed_notes = resolution.failed_attempts_summary
        if not failed_notes:
            failed_list = [
                f"- {a.action_taken} -> FAILED ({a.observation})"
                for a in incident.attempts
                if a.outcome == "failed"
            ]
            failed_notes = "\n".join(failed_list) if failed_list else "None logged."

        content = (
            f"RESOLVED incident {incident.id} on service '{incident.service}' ({incident.environment}).\n"
            f"Title: {incident.title}\n"
            f"Symptoms: {incident.symptoms}\n"
            f"Verified Root Cause: {resolution.root_cause}\n"
            f"Winning Fix That Worked: {resolution.winning_fix}\n"
            f"Resolution Summary: {resolution.resolution_summary}\n"
            f"Failed Troubleshooting Attempts To Avoid:\n{failed_notes}\n"
            f"Prevention Notes: {resolution.prevention_notes or 'None specified.'}"
        )
        doc_id = f"{incident.id}-resolution"
        try:
            res = await client.aretain(
                bank_id=self.settings.hindsight_bank_id,
                content=content,
                context=f"postmortem_resolution:{incident.service}",
                document_id=doc_id,
                timestamp=datetime.now(timezone.utc).isoformat(),
                metadata={
                    "incident_id": incident.id,
                    "service": incident.service,
                    "event_type": "incident_resolved",
                },
                tags=tags,
                retain_async=False,
            )
            return {
                "operation": "retain",
                "event_type": "incident_resolved",
                "document_id": doc_id,
                "bank_id": self.settings.hindsight_bank_id,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "raw_response": self._safe_serialize(res),
            }
        except Exception as exc:
            raise HindsightIntegrationError(f"Hindsight aretain (resolution) failed: {exc}") from exc

    async def recall_memories(
        self,
        query: str,
        tags: Optional[List[str]] = None,
        budget: str = "mid",
        max_tokens: int = 4096,
    ) -> List[MemoryEvidenceItem]:
        """Run genuine Hindsight multi-strategy TEMPR recall."""
        await self.ensure_bank()
        client = self._get_client()
        kwargs: Dict[str, Any] = {
            "bank_id": self.settings.hindsight_bank_id,
            "query": query,
            "budget": budget,
            "max_tokens": max_tokens,
        }
        if tags:
            kwargs["tags"] = tags
            kwargs["tags_match"] = "any"

        try:
            response = await client.arecall(**kwargs)
        except Exception as exc:
            raise HindsightIntegrationError(f"Hindsight arecall failed: {exc}") from exc

        raw_results = getattr(response, "results", None) or []
        items: List[MemoryEvidenceItem] = []
        for mem in raw_results:
            text = getattr(mem, "text", None) or (mem.get("text") if isinstance(mem, dict) else str(mem))
            mem_type = getattr(mem, "type", None) or (mem.get("type") if isinstance(mem, dict) else None)
            context = getattr(mem, "context", None) or (mem.get("context") if isinstance(mem, dict) else None)
            mem_tags = getattr(mem, "tags", None) or (mem.get("tags") if isinstance(mem, dict) else []) or []
            occurred = (
                getattr(mem, "occurred_start", None)
                or getattr(mem, "mentioned_at", None)
                or (mem.get("occurred_start") if isinstance(mem, dict) else None)
            )
            mem_id = getattr(mem, "id", None) or (mem.get("id") if isinstance(mem, dict) else None)

            raw_scores = getattr(mem, "scores", None) or (mem.get("scores") if isinstance(mem, dict) else None)
            score_val: Optional[float] = None
            if raw_scores is not None:
                if isinstance(raw_scores, dict):
                    candidate = raw_scores.get("final") or raw_scores.get("reranker") or raw_scores.get("semantic")
                else:
                    candidate = (
                        getattr(raw_scores, "final", None)
                        or getattr(raw_scores, "reranker", None)
                        or getattr(raw_scores, "semantic", None)
                    )
                if isinstance(candidate, (int, float)):
                    score_val = float(candidate)
            elif isinstance(getattr(mem, "score", None), (int, float)):
                score_val = float(getattr(mem, "score"))

            items.append(
                MemoryEvidenceItem(
                    id=str(mem_id) if mem_id is not None else None,
                    text=str(text),
                    memory_type=str(mem_type) if mem_type is not None else None,
                    context=str(context) if context is not None else None,
                    tags=[str(t) for t in mem_tags],
                    occurred_at=str(occurred) if occurred is not None else None,
                    score=score_val,
                )
            )
        return items

    async def reflect_on_incident(
        self,
        query: str,
        context: Optional[str] = None,
        tags: Optional[List[str]] = None,
        budget: str = "mid",
    ) -> ReflectSynthesis:
        """Run genuine Hindsight reflect() for evidence-grounded reasoning with citations."""
        await self.ensure_bank()
        client = self._get_client()
        kwargs: Dict[str, Any] = {
            "bank_id": self.settings.hindsight_bank_id,
            "query": query,
            "budget": budget,
            "include_facts": True,
        }
        if context:
            kwargs["context"] = context
        if tags:
            kwargs["tags"] = tags
            kwargs["tags_match"] = "any"

        try:
            response = await client.areflect(**kwargs)
        except Exception as exc:
            raise HindsightIntegrationError(f"Hindsight areflect failed: {exc}") from exc

        text = getattr(response, "text", None) or (
            response.get("text") if isinstance(response, dict) else str(response)
        )
        raw_based_on = getattr(response, "based_on", None) or (
            response.get("based_on") if isinstance(response, dict) else None
        )
        based_on: List[Dict[str, Any]] = []
        if isinstance(raw_based_on, list):
            for item in raw_based_on:
                serialized = self._safe_serialize(item)
                based_on.append(serialized if isinstance(serialized, dict) else {"value": serialized})
        elif raw_based_on is not None:
            # ReflectBasedOn(memories=[...], mental_models=[...], directives=[...])
            serialized_obj = self._safe_serialize(raw_based_on)
            if isinstance(serialized_obj, dict):
                for source_kind in ("memories", "mental_models", "directives"):
                    entries = serialized_obj.get(source_kind) or []
                    if isinstance(entries, list):
                        for entry in entries:
                            if isinstance(entry, dict):
                                based_on.append({"source_kind": source_kind, **entry})
                            else:
                                based_on.append({"source_kind": source_kind, "value": entry})
        return ReflectSynthesis(text=str(text), based_on=based_on)

    async def health_check(self) -> Dict[str, Any]:
        if not self.settings.hindsight_configured:
            return {
                "configured": False,
                "reachable": False,
                "base_url": self.settings.hindsight_base_url,
                "bank_id": self.settings.hindsight_bank_id,
                "error": "HINDSIGHT_API_KEY is missing in backend/.env",
            }
        try:
            client = self._get_client()
            await self.ensure_bank()
            # Perform a lightweight recall probe to prove live API connectivity
            await client.arecall(
                bank_id=self.settings.hindsight_bank_id,
                query="healthcheck",
                budget="low",
                max_tokens=128,
            )
            return {
                "configured": True,
                "reachable": True,
                "base_url": self.settings.hindsight_base_url,
                "bank_id": self.settings.hindsight_bank_id,
            }
        except Exception as exc:
            return {
                "configured": True,
                "reachable": False,
                "base_url": self.settings.hindsight_base_url,
                "bank_id": self.settings.hindsight_bank_id,
                "error": str(exc),
            }

    @staticmethod
    def _build_tags(incident: IncidentRecord, extra: Optional[List[str]] = None) -> List[str]:
        tags = {
            f"service:{incident.service.lower()}",
            f"env:{incident.environment.lower()}",
            f"severity:{incident.severity.lower()}",
        }
        for t in incident.tags:
            cleaned = t.strip().lower()
            if cleaned:
                tags.add(cleaned)
        if extra:
            for e in extra:
                tags.add(e)
        return sorted(tags)

    @staticmethod
    def _safe_serialize(obj: Any) -> Any:
        if obj is None or isinstance(obj, (str, int, float, bool)):
            return obj
        if isinstance(obj, dict):
            return {str(k): HindsightService._safe_serialize(v) for k, v in obj.items()}
        if isinstance(obj, (list, tuple)):
            return [HindsightService._safe_serialize(x) for x in obj]
        if hasattr(obj, "model_dump"):
            return HindsightService._safe_serialize(obj.model_dump())
        if hasattr(obj, "__dict__"):
            return HindsightService._safe_serialize(vars(obj))
        return str(obj)

    async def close(self) -> None:
        if self._client is not None:
            try:
                await self._client.aclose()
            except Exception:
                pass
            self._client = None
