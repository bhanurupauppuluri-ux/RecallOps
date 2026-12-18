from datetime import datetime, timezone
from unittest.mock import AsyncMock

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.models import (
    GroqAnalysis,
    MemoryEvidenceItem,
    RecommendedAction,
    ReflectSynthesis,
    RootCauseHypothesis,
)


def test_health_endpoint_reports_mongodb_and_missing_keys():
    settings = Settings(
        groq_api_key="",
        hindsight_api_key="",
        mongodb_db_name="recallops_test",
    )
    app = create_app(custom_settings=settings)
    with TestClient(app) as client:
        resp = client.get("/api/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["app"] == "RecallOps"
        assert data["services"]["mongodb"]["connected"] is True
        assert data["services"]["groq"]["configured"] is False
        assert data["services"]["hindsight"]["configured"] is False
        assert data["status"] == "degraded"


def test_create_incident_without_keys_returns_503_when_auto_investigate():
    settings = Settings(
        groq_api_key="",
        hindsight_api_key="",
        mongodb_db_name="recallops_test",
    )
    app = create_app(custom_settings=settings)
    with TestClient(app) as client:
        resp = client.post(
            "/api/incidents",
            json={
                "title": "API 504 timeout",
                "service": "checkout-api",
                "severity": "high",
                "symptoms": "Requests timing out at ingress",
                "auto_investigate": True,
            },
        )
        assert resp.status_code == 503
        assert "GROQ_API_KEY" in resp.json()["detail"]


def test_full_incident_lifecycle_with_mongodb_and_service_contracts():
    settings = Settings(
        groq_api_key="test-groq-placeholder",
        hindsight_api_key="test-hindsight-placeholder",
        mongodb_db_name="recallops_test",
    )
    app = create_app(custom_settings=settings)
    with TestClient(app) as client:
        # Clean test collection
        app.state.mongo_service._collection().delete_many({})

        # Stub only external HTTP boundary methods on the services to verify orchestration order & MongoDB writes
        app.state.hindsight_service.recall_memories = AsyncMock(
            return_value=[
                MemoryEvidenceItem(
                    id="mem-1",
                    text="Previous checkout-api 504 was caused by Redis Sentinel quorum mismatch.",
                    memory_type="experience",
                    context="postmortem_resolution:checkout-api",
                    tags=["service:checkout-api", "incident_resolved"],
                    score=0.91,
                )
            ]
        )
        app.state.hindsight_service.reflect_on_incident = AsyncMock(
            return_value=ReflectSynthesis(
                text="Prior checkout-api stalls stemmed from Redis Sentinel failover quorum issues; raising DB connections failed.",
                based_on=[{"source_kind": "memories", "id": "mem-1"}],
            )
        )
        app.state.hindsight_service.retain_incident_report = AsyncMock(
            return_value={
                "operation": "retain",
                "event_type": "incident_reported",
                "document_id": "INC-TEST-report",
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        )
        app.state.hindsight_service.retain_attempt = AsyncMock(
            return_value={
                "operation": "retain",
                "event_type": "attempt_failed",
                "document_id": "INC-TEST-attempt-1",
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        )
        app.state.hindsight_service.retain_resolution = AsyncMock(
            return_value={
                "operation": "retain",
                "event_type": "incident_resolved",
                "document_id": "INC-TEST-resolution",
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        )
        app.state.groq_service.analyze_incident = AsyncMock(
            return_value=GroqAnalysis(
                summary="Checkout latency matches historical Redis Sentinel quorum stall.",
                likely_root_causes=[
                    RootCauseHypothesis(
                        cause="Redis Sentinel quorum misconfiguration",
                        confidence="high",
                        rationale="Matches recalled postmortem memory.",
                        memory_supported=True,
                    )
                ],
                recommended_actions=[
                    RecommendedAction(
                        step="Check Sentinel quorum and master failover state",
                        command_or_check="redis-cli -p 26379 SENTINEL masters",
                        rationale="Resolved prior incident mem-1.",
                        priority="immediate",
                        grounded_in_memory=True,
                    )
                ],
                avoid_failed_paths=[],
                evidence_summary="Backed by mem-1.",
                memory_influence_note="Hindsight recall surfaced prior Redis Sentinel postmortem.",
                model=settings.groq_model,
            )
        )

        # 1. Create & investigate
        create_resp = client.post(
            "/api/incidents",
            json={
                "title": "Checkout service stalls on payment confirmation",
                "service": "checkout-api",
                "severity": "critical",
                "symptoms": "p99 latency spiked to 30s and upstream returns 504",
                "auto_investigate": True,
            },
        )
        assert create_resp.status_code == 201
        inc = create_resp.json()
        inc_id = inc["id"]
        assert inc["status"] == "investigating"
        assert inc["latest_investigation"]["memory_retained"] is True
        assert len(inc["latest_investigation"]["recalled_memories"]) == 1
        assert inc["latest_investigation"]["analysis"]["likely_root_causes"][0]["memory_supported"] is True

        # 2. Log failed troubleshooting attempt
        attempt_resp = client.post(
            f"/api/incidents/{inc_id}/attempts",
            json={
                "action_taken": "Restarted checkout-api pods",
                "outcome": "failed",
                "observation": "504 errors resumed within 15 seconds.",
                "author": "oncall-sre",
            },
        )
        assert attempt_resp.status_code == 200
        assert len(attempt_resp.json()["attempts"]) == 1
        assert attempt_resp.json()["attempts"][0]["retained_in_hindsight"] is True

        # 3. Resolve incident
        resolve_resp = client.post(
            f"/api/incidents/{inc_id}/resolve",
            json={
                "root_cause": "Redis Sentinel quorum set to 2 with 1 replica down",
                "winning_fix": "Restored healthy Sentinel node and fixed quorum=2 across 3 nodes",
                "resolution_summary": "Failover completed and p99 returned to 120ms.",
            },
        )
        assert resolve_resp.status_code == 200
        resolved = resolve_resp.json()
        assert resolved["status"] == "resolved"
        assert resolved["resolution"]["retained_in_hindsight"] is True
        assert len(resolved["hindsight_events"]) == 3

        # Cleanup test database collection
        app.state.mongo_service._collection().delete_many({})


def test_health_probe_checks_groq_and_hindsight_reachability():
    settings = Settings(
        groq_api_key="test-groq-placeholder",
        groq_model="llama-3.3-70b-versatile",
        hindsight_api_key="test-hindsight-placeholder",
        mongodb_db_name="recallops_test",
    )
    app = create_app(custom_settings=settings)
    with TestClient(app) as client:
        app.state.groq_service.health_check = AsyncMock(
            return_value={
                "configured": True,
                "reachable": True,
                "model": "openai/gpt-oss-120b",
                "configured_model_available": False,
                "error": None,
            }
        )
        app.state.hindsight_service.health_check = AsyncMock(
            return_value={
                "configured": True,
                "reachable": True,
                "base_url": "https://api.hindsight.ai",
                "bank_id": "recallops-prod-incidents",
            }
        )
        resp = client.get("/api/health?probe=true")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ready"
        assert data["services"]["groq"]["reachable"] is True
        assert data["services"]["hindsight"]["reachable"] is True

