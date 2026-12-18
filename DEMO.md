# RecallOps — Live Demo Guide & Presentation Script

This guide walks through a complete **3-minute live demonstration** showing how RecallOps uses **Hindsight persistent memory** (`retain`, `recall`, `reflect`) + **Groq** to turn past production failures into immediate, evidence-backed incident guidance.

---

## Part 1: Pre-Demo Checklist (30 Seconds Before Presenting)

1. Confirm MongoDB is running (`mongodb://localhost:27017`).
2. Start the backend in terminal 1:
   ```powershell
   cd D:\projects\RecallOps\backend
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
   ```
3. Start the frontend in terminal 2:
   ```powershell
   cd D:\projects\RecallOps\frontend
   npm.cmd run dev
   ```
4. Open **http://localhost:5173** and click **Verify Live** in the top header.
   - Confirm all three pills turn green: **MongoDB**, **Groq Live**, and **Hindsight Live**.

---

## Part 2: Live UI Walkthrough (Step-by-Step)

### Step 1 — Submit Incident #1 (Fresh Outage)
1. Click **New Incident** -> **Demo #1: Initial 504 Incident**.
   - Title: *Checkout API returning HTTP 504 Gateway Timeout*
   - Symptoms: *Ingress reports 504 Gateway Timeout on POST /v2/checkout/confirm. p99 latency jumped from 140ms to 30.2s... Redis Sentinel logs show +odown master checkout-redis with quorum not reached.*
2. Click **Submit & Investigate**.
3. Point out to judges:
   - RecallOps automatically queries Hindsight (`recall` + `reflect`), runs Groq triage, and retains the incident (`aretain`).
   - Open the **retain() Log** tab in the Hindsight Persistent Memory Evidence panel to show the live `incident_reported` retention record.

### Step 2 — Log a Failed Troubleshooting Attempt (Teach Memory What NOT To Do)
1. Scroll to **Log Troubleshooting Attempt (Retained in Hindsight)**.
2. Click **Fill Demo Failed Attempt**:
   - Action: *Increased PostgreSQL connection pool max_connections from 100 to 300 and restarted checkout-api pods*
   - Outcome: `failed`
   - Observation: *DB CPU and active connections remained under 25%; HTTP 504 timeouts resumed within 20 seconds.*
3. Click **Log & Retain Attempt** (`aretain` stores this dead end in Hindsight).

### Step 3 — Resolve Incident #1 (Retain Verified Root Cause & Winning Fix)
1. Scroll to **Verified Resolution & Postmortem Memory**.
2. Click **Fill Demo Resolution** and then **Mark Resolved & Retain in Hindsight**:
   - Root cause: *3rd Redis Sentinel node evicted during autoscaling, breaking quorum=2.*
   - Winning fix: *Restored 3rd Sentinel instance, verified quorum=2 across 3 sentinels, and forced failover.*

### Step 4 — Submit Incident #2 (Differently Worded, Zero Shared Error Keywords!)
1. Click **New Incident** -> **Demo #2: Reworded Follow-Up**.
2. Highlight the wording difference to the judges:
   - Title: *Order confirmation endpoint hanging for 30+ seconds for shoppers*
   - Symptoms: *Customers see an endless spinner when placing an order. Worker pods show blocked coroutines waiting to acquire distributed cache mutex / session state lock after an underlying cluster node replacement.*
   - Notice: **No `"504"` and no `"Sentinel"` keywords appear anywhere in Incident #2!**
3. Click **Submit & Investigate**.
4. Show the payoff on screen:
   - **Hindsight Memory Influence** banner explains exactly how Incident #1 shaped the triage.
   - **Dead Ends to Avoid** (red warning card) immediately warns engineers **NOT** to increase PostgreSQL `max_connections` or blindly restart pods—citing the prior failed attempt!
   - **Evidence-Backed Recommended Actions** (`Grounded in Hindsight` badge) immediately recommends checking Redis Sentinel pods, quorum, and failover, with copyable `kubectl` / `redis-cli` commands.
   - Switch between **reflect() Synthesis** (with `based_on` citations) and **recall() Raw** (showing scored `world`, `experience`, and `observation` memories).

### Step 5 — Direct Memory Explorer
1. Switch to the **Memory Explorer** tab in the header.
2. Click **Run Recall + Reflect** on the default query (*"What caused checkout service timeouts and which troubleshooting steps failed?"*) to show standalone TEMPR `recall()` results alongside `reflect()` synthesis.

---

## Part 3: 3-Minute Hackathon Pitch Script

> **0:00 – 0:30 | The Problem**  
> "When production goes down at 2 AM, the hardest part isn't writing a fix—it's knowing what *actually* caused a similar outage three months ago, and which fixes wasted an hour because they didn't work. Postmortems sit unread in docs, and static keyword search misses incidents described with different symptoms."
>
> **0:30 – 1:00 | Introducing RecallOps**  
> "We built **RecallOps**, an AI-Powered Incident Intelligence Agent powered by **Hindsight** persistent memory and **Groq** ultra-fast inference. Every incident, every failed troubleshooting attempt, and every verified resolution becomes structured long-term memory—so the agent gets smarter with every outage."
>
> **1:00 – 2:15 | Live Demo**  
> *(Run Steps 1–4 above)*  
> "Here is Incident #1: Checkout API is throwing HTTP 504s. An engineer first tries increasing Postgres `max_connections`—it fails. Then they find the real root cause: an evicted Redis Sentinel node broke quorum. We log both the failed attempt and the winning fix into Hindsight.  
> Now watch what happens when a *new* outage arrives worded completely differently—no '504', no 'Sentinel', just 'order confirmation hanging with blocked cache mutex coroutines.' Before retaining anything, RecallOps calls Hindsight `recall()` and `reflect()`, retrieves the historical Redis Sentinel pattern, and feeds it to Groq. Instantly, RecallOps surfaces a red **Dead Ends to Avoid** warning against touching Postgres connections, and gives the on-call engineer the exact Sentinel recovery commands—grounded in real memory citations."
>
> **2:15 – 3:00 | Architecture & Impact**  
> "Under the hood, FastAPI orchestrates Hindsight (`aretain`, `arecall`, `areflect`), Groq (`AsyncGroq` structured JSON triage), and MongoDB for operational audit trails, all surfaced in a real-time React + Tailwind console. RecallOps turns tribal SRE knowledge and painful dead ends into permanent, actionable institutional memory."
