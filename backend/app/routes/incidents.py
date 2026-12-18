from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, HTTPException, Request, status

from app.models import (
    AttemptCreate,
    IncidentCreate,
    IncidentRecord,
    InvestigationResult,
    MemoryQueryRequest,
    ResolveIncidentRequest,
)
from app.services.groq_service import GroqIntegrationError
from app.services.hindsight_service import HindsightIntegrationError

router = APIRouter(prefix="/api", tags=["incidents", "memory"])


def _build_recall_query(incident: IncidentRecord) -> str:
    parts = [
        f"Service: {incident.service}",
        f"Title: {incident.title}",
        f"Symptoms: {incident.symptoms}",
    ]
    if incident.recent_changes:
        parts.append(f"Recent changes: {incident.recent_changes}")
    return "\n".join(parts)


def _build_reflect_query(incident: IncidentRecord) -> str:
    return (
        f"An incident is occurring on service '{incident.service}' ({incident.environment}): "
        f"{incident.title}. Symptoms: {incident.symptoms}. "
        f"Based on past incidents, root causes, verified fixes, and failed troubleshooting attempts, "
        f"what caused similar issues, what fixes worked, and what troubleshooting attempts failed?"
    )


async def _run_investigation(request: Request, incident: IncidentRecord) -> IncidentRecord:
    hindsight_service = request.app.state.hindsight_service
    groq_service = request.app.state.groq_service
    mongo_service = request.app.state.mongo_service
    settings = request.app.state.settings

    recall_query = _build_recall_query(incident)
    reflect_query = _build_reflect_query(incident)

    # Step 1: Retrieve relevant prior memories and reflection BEFORE retaining this incident
    # so the current incident doesn't pollute its own historical lookup.
    recalled_memories = await hindsight_service.recall_memories(
        query=recall_query,
        budget="mid",
    )
    reflect_synthesis = await hindsight_service.reflect_on_incident(
        query=reflect_query,
        context=f"investigating:{incident.service}:{incident.severity}",
        budget="mid",
    )

    # Step 2: Analyze with Groq using live symptoms + Hindsight recall + Hindsight reflect
    analysis = await groq_service.analyze_incident(
        incident=incident,
        recalled_memories=recalled_memories,
        reflect_synthesis=reflect_synthesis,
    )

    # Step 3: Retain this incident report in Hindsight persistent memory (only if not yet retained)
    already_retained = any(
        ev.get("event_type") == "incident_reported" for ev in incident.hindsight_events
    )
    retain_event = None
    memory_retained = already_retained
    if not already_retained:
        retain_event = await hindsight_service.retain_incident_report(incident)
        memory_retained = True

    investigation = InvestigationResult(
        investigated_at=datetime.now(timezone.utc),
        recall_query=recall_query,
        recalled_memories=recalled_memories,
        reflect_synthesis=reflect_synthesis,
        analysis=analysis,
        memory_retained=memory_retained,
        hindsight_bank_id=settings.hindsight_bank_id,
    )

    updated = await mongo_service.save_investigation(
        incident_id=incident.id,
        investigation=investigation,
        hindsight_event=retain_event,
    )
    if not updated:
        raise HTTPException(status_code=404, detail=f"Incident {incident.id} not found")
    return updated


@router.get("/incidents", response_model=List[IncidentRecord])
async def list_incidents(request: Request, limit: int = 50):
    mongo_service = request.app.state.mongo_service
    return await mongo_service.list_incidents(limit=limit)


@router.get("/incidents/{incident_id}", response_model=IncidentRecord)
async def get_incident(request: Request, incident_id: str):
    mongo_service = request.app.state.mongo_service
    incident = await mongo_service.get_incident(incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail=f"Incident {incident_id} not found")
    return incident


@router.post("/incidents", response_model=IncidentRecord, status_code=status.HTTP_201_CREATED)
async def create_incident(request: Request, payload: IncidentCreate):
    settings = request.app.state.settings
    mongo_service = request.app.state.mongo_service

    if payload.auto_investigate:
        missing = []
        if not settings.groq_configured:
            missing.append("GROQ_API_KEY")
        if not settings.hindsight_configured:
            missing.append("HINDSIGHT_API_KEY")
        if missing:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=(
                    f"Missing required API key(s) in backend/.env: {', '.join(missing)}. "
                    "Add them and restart the backend, or disable auto_investigate to log the incident only."
                ),
            )

    incident = await mongo_service.create_incident(payload)
    if not payload.auto_investigate:
        return incident

    try:
        return await _run_investigation(request, incident)
    except (HindsightIntegrationError, GroqIntegrationError) as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.post("/incidents/{incident_id}/investigate", response_model=IncidentRecord)
async def investigate_incident(request: Request, incident_id: str):
    mongo_service = request.app.state.mongo_service
    incident = await mongo_service.get_incident(incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail=f"Incident {incident_id} not found")

    try:
        return await _run_investigation(request, incident)
    except (HindsightIntegrationError, GroqIntegrationError) as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.post("/incidents/{incident_id}/attempts", response_model=IncidentRecord)
async def log_attempt(request: Request, incident_id: str, payload: AttemptCreate):
    mongo_service = request.app.state.mongo_service
    hindsight_service = request.app.state.hindsight_service

    incident = await mongo_service.get_incident(incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail=f"Incident {incident_id} not found")

    try:
        retain_event = await hindsight_service.retain_attempt(incident, payload)
    except HindsightIntegrationError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    updated = await mongo_service.add_attempt(
        incident_id=incident_id,
        payload=payload,
        retained_in_hindsight=True,
        hindsight_status="retained",
        hindsight_event=retain_event,
    )
    if not updated:
        raise HTTPException(status_code=404, detail=f"Incident {incident_id} not found")
    return updated


@router.post("/incidents/{incident_id}/resolve", response_model=IncidentRecord)
async def resolve_incident(request: Request, incident_id: str, payload: ResolveIncidentRequest):
    mongo_service = request.app.state.mongo_service
    hindsight_service = request.app.state.hindsight_service

    incident = await mongo_service.get_incident(incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail=f"Incident {incident_id} not found")

    try:
        retain_event = await hindsight_service.retain_resolution(incident, payload)
    except HindsightIntegrationError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    updated = await mongo_service.resolve_incident(
        incident_id=incident_id,
        payload=payload,
        retained_in_hindsight=True,
        hindsight_event=retain_event,
    )
    if not updated:
        raise HTTPException(status_code=404, detail=f"Incident {incident_id} not found")
    return updated


@router.post("/memory/recall")
async def recall_memory(request: Request, payload: MemoryQueryRequest):
    hindsight_service = request.app.state.hindsight_service
    settings = request.app.state.settings
    try:
        results = await hindsight_service.recall_memories(
            query=payload.query,
            tags=payload.tags,
            budget=payload.budget,
        )
        return {
            "bank_id": settings.hindsight_bank_id,
            "query": payload.query,
            "count": len(results),
            "results": results,
        }
    except HindsightIntegrationError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.post("/memory/reflect")
async def reflect_memory(request: Request, payload: MemoryQueryRequest):
    hindsight_service = request.app.state.hindsight_service
    settings = request.app.state.settings
    try:
        synthesis = await hindsight_service.reflect_on_incident(
            query=payload.query,
            tags=payload.tags,
            budget=payload.budget,
        )
        return {
            "bank_id": settings.hindsight_bank_id,
            "query": payload.query,
            "synthesis": synthesis,
        }
    except HindsightIntegrationError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
