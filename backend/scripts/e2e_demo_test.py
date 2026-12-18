"""
End-to-end live verification script for RecallOps (Phase 4).
Requires real GROQ_API_KEY and HINDSIGHT_API_KEY in backend/.env and running MongoDB.

Usage:
    D:\\projects\\RecallOps\\backend\\.venv\\Scripts\\python.exe scripts/e2e_demo_test.py
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import create_app


def main() -> int:
    settings = get_settings()
    if not settings.groq_configured or not settings.hindsight_configured:
        print("ERROR: Missing GROQ_API_KEY or HINDSIGHT_API_KEY in backend/.env")
        return 1

    app = create_app(settings)
    with TestClient(app) as client:
        print("1. Checking /api/health?probe=true ...")
        health = client.get("/api/health?probe=true").json()
        print("Health:", health)
        if health["status"] != "ready":
            print("ERROR: Services are not ready:", health)
            return 1

        print("\n2. Submitting initial incident #1 (Checkout API 504)...")
        inc1_resp = client.post(
            "/api/incidents",
            json={
                "title": "Checkout API returning HTTP 504 Gateway Timeout",
                "service": "checkout-api",
                "environment": "production",
                "severity": "critical",
                "symptoms": (
                    "Ingress reports 504 Gateway Timeout on POST /v2/checkout/confirm. "
                    "p99 latency jumped to 30.2s. Redis Sentinel logs show +odown master "
                    "checkout-redis with quorum not reached."
                ),
                "recent_changes": "Scaled checkout-worker deployment from 6 to 12 pods.",
                "tags": ["checkout", "timeout", "redis-sentinel"],
                "auto_investigate": True,
            },
        )
        assert inc1_resp.status_code == 201, inc1_resp.text
        inc1 = inc1_resp.json()
        print(f"Created {inc1['id']} | memory_retained={inc1['latest_investigation']['memory_retained']}")

        print("\n3. Logging FAILED troubleshooting attempt (retained in Hindsight)...")
        att_resp = client.post(
            f"/api/incidents/{inc1['id']}/attempts",
            json={
                "action_taken": "Increased PostgreSQL max_connections from 100 to 300 and restarted pods",
                "outcome": "failed",
                "observation": "DB connections stayed under 25%; 504 timeouts resumed after 20s.",
                "author": "oncall-sre",
            },
        )
        assert att_resp.status_code == 200, att_resp.text

        print("\n4. Resolving incident #1 with verified root cause & winning fix...")
        res_resp = client.post(
            f"/api/incidents/{inc1['id']}/resolve",
            json={
                "root_cause": "3rd Redis Sentinel node was evicted, leaving quorum=2 unreachable and blocking lock failover.",
                "winning_fix": "Restored 3rd Redis Sentinel instance, verified quorum=2 across 3 sentinels, and triggered failover.",
                "resolution_summary": "p99 latency recovered to 135ms and 504 rate dropped to 0%.",
                "prevention_notes": "Add PodDisruptionBudget minAvailable=2 for redis-sentinel.",
            },
        )
        assert res_resp.status_code == 200, res_resp.text

        print("\n5. Submitting differently-worded follow-up incident #2 (no '504' or 'Sentinel' keywords)...")
        inc2_resp = client.post(
            "/api/incidents",
            json={
                "title": "Order confirmation endpoint hanging for 30+ seconds for shoppers",
                "service": "checkout-api",
                "environment": "production",
                "severity": "critical",
                "symptoms": (
                    "Customers see an endless spinner when placing an order. Worker pods show "
                    "blocked coroutines waiting on distributed cache mutex / session state lock "
                    "after cluster autoscaler replaced one node."
                ),
                "recent_changes": "Cluster autoscaler replaced one cache node 10 minutes ago.",
                "tags": ["checkout", "latency", "cache-lock"],
                "auto_investigate": True,
            },
        )
        assert inc2_resp.status_code == 201, inc2_resp.text
        inc2 = inc2_resp.json()
        inv2 = inc2["latest_investigation"]

        print(f"\nIncident #2 ID: {inc2['id']}")
        print(f"Hindsight recalled memories count: {len(inv2['recalled_memories'])}")
        for i, m in enumerate(inv2["recalled_memories"], 1):
            print(f"  Recall #{i} [{m.get('memory_type')}]: {m['text'][:140]}...")
        print(f"\nHindsight reflect() synthesis:\n  {inv2['reflect_synthesis']['text']}")
        print(f"\nGroq memory_influence_note:\n  {inv2['analysis']['memory_influence_note']}")
        print(f"\nGroq avoid_failed_paths: {inv2['analysis']['avoid_failed_paths']}")
        print(f"Groq top recommendation: {inv2['analysis']['recommended_actions'][0] if inv2['analysis']['recommended_actions'] else None}")

        print("\n6. Testing direct /api/memory/recall and /api/memory/reflect endpoints...")
        recall_resp = client.post(
            "/api/memory/recall",
            json={"query": "checkout service timeouts and failed troubleshooting steps", "budget": "mid"},
        )
        assert recall_resp.status_code == 200, recall_resp.text
        recall_data = recall_resp.json()
        print(f"Direct recall count: {recall_data['count']} (bank={recall_data['bank_id']})")
        assert recall_data["count"] > 0

        reflect_resp = client.post(
            "/api/memory/reflect",
            json={"query": "What caused checkout stalls and what should engineers avoid?", "budget": "mid"},
        )
        assert reflect_resp.status_code == 200, reflect_resp.text
        reflect_data = reflect_resp.json()
        print(f"Direct reflect based_on citations: {len(reflect_data['synthesis']['based_on'])}")
        assert bool(reflect_data["synthesis"]["text"].strip())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
