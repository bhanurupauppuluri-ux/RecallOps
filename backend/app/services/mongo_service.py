import asyncio
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from pymongo import DESCENDING, MongoClient
from pymongo.errors import PyMongoError

from app.config import Settings
from app.models import (
    AttemptCreate,
    AttemptRecord,
    IncidentCreate,
    IncidentRecord,
    IncidentResolution,
    InvestigationResult,
    ResolveIncidentRequest,
)


class MongoService:
    """Operational store for incidents, investigation history, and troubleshooting attempts."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self._client: Optional[MongoClient] = None

    def _get_client(self) -> MongoClient:
        if self._client is None:
            self._client = MongoClient(
                self.settings.mongodb_uri,
                serverSelectionTimeoutMS=3000,
                connectTimeoutMS=3000,
            )
        return self._client

    def _collection(self):
        client = self._get_client()
        return client[self.settings.mongodb_db_name]["incidents"]

    def _ensure_indexes_sync(self) -> None:
        col = self._collection()
        col.create_index([("created_at", DESCENDING)])
        col.create_index("status")
        col.create_index("service")

    async def ping(self) -> Dict[str, Any]:
        def _ping():
            client = self._get_client()
            client.admin.command("ping")
            self._ensure_indexes_sync()
            count = self._collection().count_documents({})
            return {"connected": True, "database": self.settings.mongodb_db_name, "incident_count": count}

        try:
            return await asyncio.to_thread(_ping)
        except PyMongoError as exc:
            return {"connected": False, "error": str(exc)}

    @staticmethod
    def _doc_to_record(doc: Dict[str, Any]) -> IncidentRecord:
        data = dict(doc)
        data["id"] = str(data.pop("_id"))
        return IncidentRecord.model_validate(data)

    async def create_incident(self, payload: IncidentCreate) -> IncidentRecord:
        def _insert():
            now = datetime.now(timezone.utc)
            incident_id = f"INC-{uuid.uuid4().hex[:8].upper()}"
            doc = {
                "_id": incident_id,
                "title": payload.title.strip(),
                "service": payload.service.strip(),
                "environment": payload.environment.strip(),
                "severity": payload.severity,
                "status": "open",
                "symptoms": payload.symptoms.strip(),
                "recent_changes": payload.recent_changes.strip() if payload.recent_changes else None,
                "tags": [t.strip() for t in payload.tags if t.strip()],
                "created_at": now,
                "updated_at": now,
                "attempts": [],
                "latest_investigation": None,
                "resolution": None,
                "hindsight_events": [],
            }
            self._collection().insert_one(doc)
            return self._doc_to_record(doc)

        return await asyncio.to_thread(_insert)

    async def list_incidents(self, limit: int = 50) -> List[IncidentRecord]:
        def _list():
            cursor = self._collection().find({}).sort("created_at", DESCENDING).limit(limit)
            return [self._doc_to_record(doc) for doc in cursor]

        return await asyncio.to_thread(_list)

    async def get_incident(self, incident_id: str) -> Optional[IncidentRecord]:
        def _get():
            doc = self._collection().find_one({"_id": incident_id})
            return self._doc_to_record(doc) if doc else None

        return await asyncio.to_thread(_get)

    async def save_investigation(
        self,
        incident_id: str,
        investigation: InvestigationResult,
        hindsight_event: Optional[Dict[str, Any]] = None,
    ) -> Optional[IncidentRecord]:
        def _update():
            now = datetime.now(timezone.utc)
            update_ops: Dict[str, Any] = {
                "$set": {
                    "status": "investigating",
                    "updated_at": now,
                    "latest_investigation": investigation.model_dump(mode="python"),
                }
            }
            if hindsight_event:
                update_ops["$push"] = {"hindsight_events": hindsight_event}
            self._collection().update_one({"_id": incident_id}, update_ops)
            doc = self._collection().find_one({"_id": incident_id})
            return self._doc_to_record(doc) if doc else None

        return await asyncio.to_thread(_update)

    async def add_attempt(
        self,
        incident_id: str,
        payload: AttemptCreate,
        retained_in_hindsight: bool,
        hindsight_status: Optional[str] = None,
        hindsight_event: Optional[Dict[str, Any]] = None,
    ) -> Optional[IncidentRecord]:
        def _add():
            now = datetime.now(timezone.utc)
            attempt = AttemptRecord(
                attempt_id=f"ATT-{uuid.uuid4().hex[:6].upper()}",
                action_taken=payload.action_taken.strip(),
                outcome=payload.outcome,
                observation=payload.observation.strip(),
                author=payload.author.strip(),
                created_at=now,
                retained_in_hindsight=retained_in_hindsight,
                hindsight_status=hindsight_status,
            )
            update_ops: Dict[str, Any] = {
                "$set": {"updated_at": now},
                "$push": {"attempts": attempt.model_dump(mode="python")},
            }
            if hindsight_event:
                update_ops["$push"]["hindsight_events"] = hindsight_event
            self._collection().update_one({"_id": incident_id}, update_ops)
            doc = self._collection().find_one({"_id": incident_id})
            return self._doc_to_record(doc) if doc else None

        return await asyncio.to_thread(_add)

    async def resolve_incident(
        self,
        incident_id: str,
        payload: ResolveIncidentRequest,
        retained_in_hindsight: bool,
        hindsight_event: Optional[Dict[str, Any]] = None,
    ) -> Optional[IncidentRecord]:
        def _resolve():
            now = datetime.now(timezone.utc)
            resolution = IncidentResolution(
                root_cause=payload.root_cause.strip(),
                resolution_summary=payload.resolution_summary.strip(),
                winning_fix=payload.winning_fix.strip(),
                failed_attempts_summary=payload.failed_attempts_summary.strip()
                if payload.failed_attempts_summary
                else None,
                prevention_notes=payload.prevention_notes.strip() if payload.prevention_notes else None,
                resolved_at=now,
                retained_in_hindsight=retained_in_hindsight,
            )
            update_ops: Dict[str, Any] = {
                "$set": {
                    "status": "resolved",
                    "updated_at": now,
                    "resolution": resolution.model_dump(mode="python"),
                }
            }
            if hindsight_event:
                update_ops["$push"] = {"hindsight_events": hindsight_event}
            self._collection().update_one({"_id": incident_id}, update_ops)
            doc = self._collection().find_one({"_id": incident_id})
            return self._doc_to_record(doc) if doc else None

        return await asyncio.to_thread(_resolve)

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None
