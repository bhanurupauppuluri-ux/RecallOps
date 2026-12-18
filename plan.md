# RecallOps — MVP Implementation Plan

**Event:** Hack With Hyderabad 4.0 (Deadline: Dec 18, 2026, 11:59 PM IST)  
**Goal:** Working, demonstrable AI-Powered Incident Intelligence Agent with genuine Hindsight persistent memory (`retain`, `recall`, `reflect`), Groq analysis, FastAPI backend, MongoDB operational store, and React + Vite + Tailwind CSS dashboard.

## Verified Prerequisites & Architecture Decision

- **Python:** `3.15.0` (`py`) with `pip 26.2.1`
- **Node.js:** `v24.22.0` with `npm.cmd` / `npx.cmd` `11.19.1`
- **MongoDB:** Windows `MongoDB` service running (`mongodb://localhost:27017`)
- **Git:** `2.56.0.windows.2`
- **Hindsight SDK Choice:** Official `hindsight-client` (`1.3.2`) over `hindsight-all`. `hindsight-all` depends on `onnxruntime`, `asyncpg`, and `winloop`, which do not publish Python 3.15 Windows wheels; `hindsight-client` installs cleanly on Python 3.15 and connects to Hindsight Cloud (`https://api.hindsight.ai`) or any self-hosted Hindsight server (`HINDSIGHT_BASE_URL`).

## System Architecture

```text
React + Vite + Tailwind UI (frontend/)
        │  REST JSON (/api/*)
        ▼
FastAPI Backend (backend/app/)
  ├── MongoDB (pymongo) ────► Structured incident records, timelines, failed/working attempts
  ├── Hindsight SDK ────────► aretain (incidents + fixes + failed attempts)
  │   (hindsight-client)      arecall (TEMPR multi-strategy memory retrieval)
  │                           areflect (evidence-grounded synthesis w/ cited facts)
  └── Groq SDK (AsyncGroq) ─► Fast triage, root-cause hypotheses, evidence-backed actions
```

## Phased Execution

1. **Phase 1 — Inspect & Prepare:** Verify prerequisites, initialize Git & `.gitignore`, create `backend/.venv`, install Python dependencies, scaffold `frontend/` (React + Vite + Tailwind).
2. **Phase 2 — Backend (`backend/`):**
   - `app/config.py`: `pydantic-settings` env configuration (`GROQ_API_KEY`, `HINDSIGHT_API_KEY`, `HINDSIGHT_BASE_URL`, `HINDSIGHT_BANK_ID`, `MONGODB_URI`).
   - `app/services/hindsight_service.py`: Genuine `acreate_bank`, `aretain`, `arecall`, `areflect` (`include_facts=True`) with structured incident, failed-attempt, and resolution memories.
   - `app/services/groq_service.py`: Structured JSON incident investigation combining live symptoms, Hindsight recalled memories, and Hindsight reflection synthesis.
   - `app/services/mongo_service.py`: Incident CRUD, investigation runs, and troubleshooting attempt logs.
   - `app/routes/incidents.py` & `app/routes/health.py`: Full REST API (`/api/health`, `/api/incidents`, `/api/incidents/{id}/investigate`, `/api/incidents/{id}/attempts`, `/api/incidents/{id}/resolve`, `/api/memory/recall`, `/api/memory/reflect`).
3. **Phase 3 — Frontend (`frontend/`):**
   - Dark-mode DevOps Incident Intelligence console with:
     - System status bar (FastAPI, MongoDB, Groq, Hindsight readiness)
     - Incident Submission & Quick-Demo Presets (initial incident + semantically reworded follow-up)
     - Investigation Results (severity, root cause hypothesis, evidence-backed recommended steps, warnings against previously failed attempts)
     - Hindsight Memory Evidence Panel (`recall` raw memories with scores/types/tags + `reflect` synthesis & `based_on` citations)
     - Feedback Loop (log failed troubleshooting attempt or mark resolved with root cause & fix -> triggers genuine `aretain` into Hindsight)
     - Incident History & Direct Memory Explorer (`recall` / `reflect` query box)
4. **Phase 4 — End-to-End Verification (Done):**
   - Verified backend unit/contract tests (`4/4` pytest passed) and frontend production build (`vite build` passed).
   - Verified live connectivity (`/api/health?probe=true`) to MongoDB, Groq (`openai/gpt-oss-120b` + automatic fallback), and Hindsight Cloud (`https://api.hindsight.ai`).
   - Verified live E2E workflow (`scripts/e2e_demo_test.py`): retain incident #1 (with failed attempt + verified fix), submit differently-worded incident #2, verify Hindsight `arecall` + `areflect` retrieve incident #1 and Groq warns against failed attempts, plus direct `/api/memory/recall` and `/api/memory/reflect`.
5. **Phase 5 — Submission Readiness (Done):**
   - Created `README.md`, `ARCHITECTURE.md`, and `DEMO.md` (setup instructions, architecture docs, and hackathon demo presentation script), verified `.gitignore` excludes `.env`.
