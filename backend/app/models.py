from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


SeverityLevel = Literal["critical", "high", "medium", "low"]
IncidentStatus = Literal["open", "investigating", "resolved"]
AttemptOutcome = Literal["failed", "partial", "succeeded"]


class IncidentCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    service: str = Field(..., min_length=1, max_length=120)
    environment: str = Field(default="production", max_length=60)
    severity: SeverityLevel = "high"
    symptoms: str = Field(..., min_length=5, max_length=6000)
    recent_changes: Optional[str] = Field(default=None, max_length=2000)
    tags: List[str] = Field(default_factory=list)
    auto_investigate: bool = True


class AttemptCreate(BaseModel):
    action_taken: str = Field(..., min_length=3, max_length=1000)
    outcome: AttemptOutcome
    observation: str = Field(..., min_length=3, max_length=2000)
    author: str = Field(default="oncall-engineer", max_length=80)


class ResolveIncidentRequest(BaseModel):
    root_cause: str = Field(..., min_length=3, max_length=2000)
    resolution_summary: str = Field(..., min_length=3, max_length=3000)
    winning_fix: str = Field(..., min_length=3, max_length=2000)
    failed_attempts_summary: Optional[str] = Field(default=None, max_length=2000)
    prevention_notes: Optional[str] = Field(default=None, max_length=2000)


class AttemptRecord(BaseModel):
    attempt_id: str
    action_taken: str
    outcome: AttemptOutcome
    observation: str
    author: str
    created_at: datetime
    retained_in_hindsight: bool = False
    hindsight_status: Optional[str] = None


class MemoryEvidenceItem(BaseModel):
    id: Optional[str] = None
    text: str
    memory_type: Optional[str] = None
    context: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    occurred_at: Optional[str] = None
    score: Optional[float] = None


class ReflectSynthesis(BaseModel):
    text: str
    based_on: List[Dict[str, Any]] = Field(default_factory=list)


class RootCauseHypothesis(BaseModel):
    cause: str
    confidence: Literal["high", "medium", "low"] = "medium"
    rationale: str
    memory_supported: bool = False


class RecommendedAction(BaseModel):
    step: str
    command_or_check: Optional[str] = None
    rationale: str
    priority: Literal["immediate", "next", "verify"] = "immediate"
    grounded_in_memory: bool = False


class AvoidFailedPath(BaseModel):
    attempted_action: str
    why_it_failed_previously: str
    source_memory: Optional[str] = None


class GroqAnalysis(BaseModel):
    summary: str
    likely_root_causes: List[RootCauseHypothesis] = Field(default_factory=list)
    recommended_actions: List[RecommendedAction] = Field(default_factory=list)
    avoid_failed_paths: List[AvoidFailedPath] = Field(default_factory=list)
    evidence_summary: str = ""
    memory_influence_note: str = ""
    model: str


class InvestigationResult(BaseModel):
    investigated_at: datetime
    recall_query: str
    recalled_memories: List[MemoryEvidenceItem] = Field(default_factory=list)
    reflect_synthesis: Optional[ReflectSynthesis] = None
    analysis: GroqAnalysis
    memory_retained: bool = False
    hindsight_bank_id: str


class IncidentResolution(BaseModel):
    root_cause: str
    resolution_summary: str
    winning_fix: str
    failed_attempts_summary: Optional[str] = None
    prevention_notes: Optional[str] = None
    resolved_at: datetime
    retained_in_hindsight: bool = False


class IncidentRecord(BaseModel):
    id: str
    title: str
    service: str
    environment: str
    severity: SeverityLevel
    status: IncidentStatus
    symptoms: str
    recent_changes: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
    attempts: List[AttemptRecord] = Field(default_factory=list)
    latest_investigation: Optional[InvestigationResult] = None
    resolution: Optional[IncidentResolution] = None
    hindsight_events: List[Dict[str, Any]] = Field(default_factory=list)


class MemoryQueryRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=1000)
    tags: Optional[List[str]] = None
    budget: Literal["low", "mid", "high"] = "mid"
