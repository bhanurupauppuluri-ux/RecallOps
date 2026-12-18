# RecallOps — System Architecture Documentation

## 1. Architectural Goals

RecallOps is designed to prove that persistent episodic & semantic memory makes AI incident response measurably smarter across outages:
1. **Strict Separation of Operational State vs. Long-Term Memory:**
   - **MongoDB** holds deterministic, queryable operational incident records (status, timestamps, UI state, raw audit trails).
   - **Hindsight** holds long-term experiential memory (`world`, `experience`, and `observation` facts) across incidents, enabling cross-incident semantic retrieval (`arecall`) and grounded synthesis (`areflect`).
2. **Preventing Self-Pollution During Investigation:**
   - When a new incident arrives, RecallOps queries Hindsight (`arecall` + `areflect`) **before** retaining the new incident report (`aretain`), guaranteeing that recalled memories come strictly from *prior* incidents rather than echoing the incoming ticket.
3. **Resilient AI Inference:**
   - **Groq** (`AsyncGroq`) receives live incident symptoms alongside Hindsight's raw recalled memories and reflection synthesis, returning strict JSON triage with explicit grounding flags (`memory_supported`, `grounded_in_memory`, `avoid_failed_paths`).

---

## 2. Component Diagram

```text
+-------------------------------------------------------------------------+
|                    React + Vite + Tailwind Dashboard                    |
|  - HeaderBar (Live /api/health?probe=true pills)                        |
|  - IncidentSidebar (History + Hindsight retain count badges)            |
|  - IncidentForm (Manual entry + Demo #1 & Demo #2 presets)              |
|  - InvestigationView (Memory Influence, Dead Ends, Actions, Evidence)   |
|  - MemoryExplorer (Direct Hindsight recall() & reflect() console)       |
+------------------------------------+------------------------------------+
                                     | HTTP /api/* (Vite dev proxy -> :8000)
                                     v
+-------------------------------------------------------------------------+
|                         FastAPI Backend (backend/app)                   |
|  Routes:                                                                |
|   - health.py    -> GET /api/health?probe=true                          |
|   - incidents.py -> /api/incidents/*, /api/memory/{recall,reflect}      |
+-----------+------------------------+------------------------+-----------+
            |                        |                        |
            v                        v                        v
+-------------------+   +-------------------------+   +-------------------+
|   MongoService    |   |    HindsightService     |   |    GroqService    |
|   (pymongo)       |   | (hindsight-client 1.3.2)|   |   (AsyncGroq)     |
|                   |   |                         |   |                   |
| - incidents CRUD  |   | - acreate_bank()        |   | - analyze_incident|
| - attempts log    |   | - aretain()             |   | - JSON schema mode|
| - resolution doc  |   | - arecall() [TEMPR]     |   | - model fallback  |
| - hindsight audit |   | - areflect() [citations]|   | - live probe      |
+---------+---------+   +------------+------------+   +---------+---------+
          |                          |                          |
          v                          v                          v
+-------------------+   +-------------------------+   +-------------------+
|  MongoDB Server   |   |  Hindsight Cloud / API  |   |   Groq API        |
|  localhost:27017  |   |  https://api.hindsight  |   |   api.groq.com    |
+-------------------+   +-------------------------+   +-------------------+
```

---

## 3. End-to-End Investigation & Memory Lifecycle

### Step A — Incident Submission & Investigation (`POST /api/incidents`)
1. `MongoService.create_incident()` persists the new incident in `recallops.incidents` with a unique ID (`INC-XXXXXXXX`).
2. `_run_investigation()` executes in strict causal order:
   - **Recall (`HindsightService.recall_memories`)**: Calls `client.arecall(bank_id, query, budget="mid", max_tokens=4096)` using service, title, symptoms, and recent changes.
   - **Reflect (`HindsightService.reflect_on_incident`)**: Calls `client.areflect(bank_id, query, context, budget="mid", include_facts=True)` to synthesize root causes, winning fixes, and failed attempts with `based_on` source citations.
   - **Analyze (`GroqService.analyze_incident`)**: Sends the active incident + recalled memories + reflect synthesis to Groq in `json_object` mode. If the configured model returns `model_not_found`, `GroqService` automatically lists available models on the account and retries with the best available chat model.
   - **Retain (`HindsightService.retain_incident_report`)**: Calls `client.aretain(..., document_id=f"{incident.id}-report", retain_async=False)` with service, environment, severity, and custom tags.
3. `MongoService.save_investigation()` stores the `InvestigationResult` and appends the `retain` audit event.

### Step B — Troubleshooting Feedback Loop (`POST /api/incidents/{id}/attempts`)
- Engineers log actions tried (`failed`, `partial`, or `succeeded`) and observed outcomes.
- `HindsightService.retain_attempt()` immediately calls `client.aretain()` with explicit outcome framing (e.g., `"FAILED troubleshooting attempt (did NOT resolve incident)"`) and tags (`troubleshooting_attempt`, `attempt_failed`).
- Future investigations on similar symptoms surface these failed attempts inside Groq's `avoid_failed_paths` warning card.

### Step C — Verified Resolution & Postmortem (`POST /api/incidents/{id}/resolve`)
- Engineers submit `root_cause`, `winning_fix`, `resolution_summary`, `failed_attempts_summary`, and `prevention_notes`.
- `HindsightService.retain_resolution()` calls `client.aretain()` with tags `["incident_resolved", "verified_fix", "postmortem"]`, compiling the full postmortem narrative for future cross-incident recall.

---

## 4. Directory Structure

```text
RecallOps/
├── README.md
├── ARCHITECTURE.md
├── DEMO.md
├── plan.md
├── .gitignore
├── backend/
│   ├── .env.example
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py                  # FastAPI app factory & lifespan cleanup
│   │   ├── config.py                # Pydantic Settings (.env loader)
│   │   ├── models.py                # Request/response & analysis schemas
│   │   ├── routes/
│   │   │   ├── health.py            # /api/health & live ?probe=true checks
│   │   │   └── incidents.py         # Incident lifecycle & /api/memory/* routes
│   │   └── services/
│   │       ├── hindsight_service.py # Genuine Hindsight aretain/arecall/areflect
│   │       ├── groq_service.py      # AsyncGroq triage + fallback + probe
│   │       └── mongo_service.py     # MongoDB CRUD & indexes
│   ├── scripts/
│   │   └── e2e_demo_test.py         # Live Phase 4 E2E verification script
│   └── tests/
│       └── test_api.py              # Automated pytest suite
└── frontend/
    ├── package.json
    ├── vite.config.js               # /api proxy to FastAPI :8000
    ├── index.html
    └── src/
        ├── App.jsx                  # Main console orchestration
        ├── api/client.js            # Fetch wrapper for backend REST API
        ├── data/demoPresets.js      # Demo #1 & Demo #2 incident presets
        └── components/
            ├── HeaderBar.jsx        # Live service pills & navigation
            ├── IncidentSidebar.jsx  # Filterable incident history
            ├── IncidentForm.jsx     # Incident intake + Demo preset buttons
            ├── InvestigationView.jsx# AI triage + Hindsight evidence + feedback
            └── MemoryExplorer.jsx   # Direct recall() + reflect() workbench
```

---

## 5. Key Design Decisions & Compatibility Notes

- **`hindsight-client==1.3.2` vs `hindsight-all`:** On Windows with Python 3.15, embedded `hindsight-all` requires `onnxruntime`, `asyncpg`, and `winloop` wheels that are not published for Python 3.15. Using the official `hindsight-client` connects cleanly via `HINDSIGHT_BASE_URL` to Hindsight Cloud (`https://api.hindsight.ai`) or any self-hosted Hindsight server.
- **Synchronous `retain_async=False`:** Ensures memories are indexed before returning from `POST /api/incidents`, `/attempts`, and `/resolve`, making consecutive demo steps deterministic.
- **Secret Hygiene:** API keys reside exclusively in `backend/.env` (git-ignored) and are never serialized into responses, logs, or MongoDB documents.
