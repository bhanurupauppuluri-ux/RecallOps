from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import Settings, get_settings
from app.routes.health import router as health_router
from app.routes.incidents import router as incidents_router
from app.services.groq_service import GroqService
from app.services.hindsight_service import HindsightService
from app.services.mongo_service import MongoService


def create_app(custom_settings: Settings | None = None) -> FastAPI:
    settings = custom_settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.settings = settings
        app.state.mongo_service = MongoService(settings)
        app.state.hindsight_service = HindsightService(settings)
        app.state.groq_service = GroqService(settings)
        yield
        await app.state.hindsight_service.close()
        await app.state.groq_service.close()
        app.state.mongo_service.close()

    app = FastAPI(
        title="RecallOps API",
        description="AI-Powered Incident Intelligence Agent backed by Hindsight persistent memory and Groq",
        version=settings.app_version,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health_router)
    app.include_router(incidents_router)
    return app


app = create_app()
