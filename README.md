# RecallOps — AI-Powered Incident Intelligence Agent

> **Built for Hack With Hyderabad 4.0**  
> An AI-powered Site Reliability Engineering (SRE) incident intelligence platform that learns from every production outage—retaining symptoms, root causes, verified fixes, and **failed troubleshooting attempts** in **Hindsight** persistent memory, and combining recalled evidence with **Groq** inference to guide faster, evidence-backed incident resolution.

---

## Why RecallOps?

When a production incident hits at 2:00 AM, on-call engineers waste critical minutes repeating troubleshooting dead ends that already failed in previous outages, or digging through scattered postmortems with different wording (`"HTTP 504 Gateway Timeout"` vs. `"Order confirmation hanging for 30+ seconds"`).

**RecallOps** closes the operational learning loop:
1. **Recalls & Reflects Before Acting:** Every new incident triggers Hindsight's multi-strategy `arecall` (TEMPR retrieval) and `areflect` (evidence-cited synthesis) *before* retaining the new event, surfacing relevant historical incidents regardless of wording.
2. **Groq-Powered Structured Triage:** Combines live symptoms with Hindsight memory evidence via `AsyncGroq` to produce root-cause hypotheses, concrete CLI/K8s remediation steps, and explicit **"Dead Ends to Avoid"** warnings.
3. **Learns From Both Wins and Failures:** Every logged troubleshooting attempt (`failed` / `partial` / `succeeded`) and verified resolution is immediately retained in Hindsight (`aretain`), compounding team memory across incidents.
4. **Operational Store + Interactive Dashboard:** Persists incident timelines in MongoDB and presents everything in a dark-mode React + Vite + Tailwind CSS DevOps console with a live **Memory Explorer**.

---

## Key Features

- **Genuine Hindsight Persistent Memory (`hindsight-client==1.3.2`)**
  - `acreate_bank` with SRE disposition & mission
  - `aretain` on incident reports, troubleshooting attempts (including failed paths), and verified postmortem resolutions
  - `arecall` multi-strategy semantic/temporal/graph memory retrieval (`world`, `experience`, `observation`)
  - `areflect` grounded reasoning with `based_on` citations
- **Groq Fast Incident Analysis (`groq>=1.0.0`)**
  - Structured JSON triage (`summary`, `likely_root_causes`, `recommended_actions`, `avoid_failed_paths`, `memory_influence_note`)
  - Resilient model resolution (`openai/gpt-oss-120b` default with automatic account-aware fallback if a configured model is unavailable)
- **FastAPI Backend (`backend/`)**
  - Async REST API with Pydantic v2 schemas, live `/api/health?probe=true` verification for MongoDB, Groq, and Hindsight, and MongoDB operational persistence
- **React + Vite + Tailwind CSS Dashboard (`frontend/`)**
  - Live system readiness header (`Verify Live` probe)
  - Incident submission with built-in **Demo #1** and **Demo #2** (reworded semantic follow-up) presets
  - Investigation workspace showing Hindsight Memory Influence, Dead Ends to Avoid, Root Cause Hypotheses, Copyable CLI Remediation Commands, and `reflect()` / `recall()` / `retain()` audit tabs
  - Dedicated **Memory Explorer** tab for ad-hoc `recall()` + `reflect()` queries

---

## Architecture Overview

See [ARCHITECTURE.md](ARCHITECTURE.md) for the full technical design, data flow, memory schemas, and API contract.

```mermaid
flowchart LR
    UI["React + Vite + Tailwind UI<br/>(frontend/)"] -->|REST JSON /api/*| API["FastAPI Backend<br/>(backend/app/)"]
    API -->|Operational CRUD| MONGO[("MongoDB<br/>recallops.incidents")]
    API -->|aretain / arecall / areflect| HS["Hindsight Memory<br/>(hindsight-client -> Cloud/Self-Hosted)"]
    API -->|Structured JSON Triage| GROQ["Groq LLM API<br/>(AsyncGroq)"]
```

---

## Tech Stack

| Layer | Technology |
| --- | --- |
| **Frontend** | React 19, Vite 6, Tailwind CSS v4, Lucide Icons |
| **Backend** | Python 3.15, FastAPI, Uvicorn, Pydantic Settings |
| **Persistent Memory** | Hindsight (`hindsight-client==1.3.2` — `aretain`, `arecall`, `areflect`, `acreate_bank`) |
| **LLM Inference** | Groq (`groq>=1.0.0` — `AsyncGroq`, default `openai/gpt-oss-120b`) |
| **Database** | MongoDB (`pymongo>=4.10.0`) |

---

## Setup & Installation Instructions

### Prerequisites
- **Python 3.11+** (tested on Python 3.15.0)
- **Node.js 20+** and `npm` (tested on Node v24.22.0 / npm 11.19.1)
- **MongoDB** running locally (`mongodb://localhost:27017`) or a MongoDB Atlas URI
- **Groq API Key** from [console.groq.com/keys](https://console.groq.com/keys)
- **Hindsight API Key** from [ui.hindsight.ai](https://ui.hindsight.ai) *(or a self-hosted Hindsight server URL)*

### 1. Configure Backend Environment

```powershell
cd D:\projects\RecallOps\backend
Copy-Item .env.example .env
```

Edit `backend/.env` and set your keys (never commit `.env`):

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b

HINDSIGHT_BASE_URL=https://api.hindsight.ai
HINDSIGHT_API_KEY=your_hindsight_api_key
HINDSIGHT_BANK_ID=recallops-prod-incidents

MONGODB_URI=mongodb://localhost:27017
MONGODB_DB_NAME=recallops
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

### 2. Install & Start Backend (FastAPI)

If the `.venv` is not yet created:

```powershell
cd D:\projects\RecallOps\backend
py -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
```

Start the FastAPI server:

```powershell
cd D:\projects\RecallOps\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

### 3. Install & Start Frontend (React + Vite)

> **Windows PowerShell note:** If `npm.ps1` is blocked by execution policy, use `npm.cmd`.

```powershell
cd D:\projects\RecallOps\frontend
npm.cmd install
npm.cmd run dev
```

Open **http://localhost:5173** in your browser.

---

## Verification & Testing

### Automated Backend Unit Tests (MongoDB + Contract Tests)
```powershell
cd D:\projects\RecallOps\backend
.\.venv\Scripts\python.exe -m pytest -v
```

### Frontend Production Build Check
```powershell
cd D:\projects\RecallOps\frontend
npm.cmd run build
```

### Live End-to-End Test (Real Groq + Hindsight + MongoDB)
```powershell
cd D:\projects\RecallOps\backend
.\.venv\Scripts\python.exe scripts\e2e_demo_test.py
```

---

## API Reference

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/health?probe=true` | Verifies MongoDB ping, live Groq model availability, and live Hindsight bank reachability |
| `GET` | `/api/incidents` | Lists stored incidents from MongoDB |
| `POST` | `/api/incidents` | Creates an incident and (when `auto_investigate=true`) runs Hindsight `recall` + `reflect`, Groq triage, and Hindsight `retain` |
| `GET` | `/api/incidents/{id}` | Retrieves full incident record, investigation evidence, attempts, and resolution |
| `POST` | `/api/incidents/{id}/investigate` | Re-runs Hindsight `recall` + `reflect` + Groq analysis on an incident |
| `POST` | `/api/incidents/{id}/attempts` | Logs a troubleshooting attempt (`failed`/`partial`/`succeeded`) and retains it in Hindsight |
| `POST` | `/api/incidents/{id}/resolve` | Marks an incident resolved and retains verified root cause, winning fix, and failed-attempt warnings in Hindsight |
| `POST` | `/api/memory/recall` | Direct Hindsight `arecall` query |
| `POST` | `/api/memory/reflect` | Direct Hindsight `areflect` synthesis with `based_on` citations |

---

## Demo & Presentation

See [DEMO.md](DEMO.md) for the complete judge walkthrough, live UI steps, and 3-minute hackathon pitch script.
