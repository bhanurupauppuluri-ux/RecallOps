from fastapi import APIRouter, Query, Request

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
async def health(request: Request, probe: bool = Query(default=False)):
    settings = request.app.state.settings
    mongo_service = request.app.state.mongo_service
    hindsight_service = request.app.state.hindsight_service
    groq_service = request.app.state.groq_service

    mongo_status = await mongo_service.ping()
    groq_status = await groq_service.health_check(probe=probe)

    if probe:
        hindsight_status = await hindsight_service.health_check()
    else:
        hindsight_status = {
            "configured": settings.hindsight_configured,
            "reachable": None,
            "base_url": settings.hindsight_base_url,
            "bank_id": settings.hindsight_bank_id,
            "error": None if settings.hindsight_configured else "HINDSIGHT_API_KEY is missing in backend/.env",
        }

    overall_ready = bool(
        mongo_status.get("connected")
        and groq_status.get("configured")
        and (groq_status.get("reachable") is not False)
        and hindsight_status.get("configured")
        and (hindsight_status.get("reachable") is not False)
    )

    return {
        "status": "ready" if overall_ready else "degraded",
        "app": settings.app_name,
        "version": settings.app_version,
        "services": {
            "mongodb": mongo_status,
            "groq": groq_status,
            "hindsight": hindsight_status,
        },
    }
