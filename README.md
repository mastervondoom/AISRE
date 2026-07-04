# Agentic SRE Remediation Demo

This repository contains a self-contained, dockerized SRE demo illustrating the contrast between traditional alerting and **agentic, memory-driven remediation**. 

The system runs entirely locally on your laptop via Docker Compose, utilizing the **Google Gemini API** for reasoning and **ChromaDB** for localized incident precedent retrieval.

---

## Architecture Overview

1. **`sample-api`**: FastAPI service instrumented to expose standard Prometheus metrics (latencies, counts) and custom metrics (`process_cpu_usage_percent`, `chaos_active`). Exposes `/chaos` control endpoints.
2. **`Prometheus`**: Scrapes metrics from `sample-api` every 5 seconds.
3. **`Alertmanager`**: Routes firing alerts to the SRE Agent's webhook.
4. **`Grafana`**: Bypasses authentication to display pre-provisioned live monitoring panels at `http://localhost:3001`.
5. **`agent`**: Python webhook receiver that reads the alert, queries ChromaDB for the closest past incident, prompts Gemini to reason about the action (`restart`, `scale`, `rollback`, `escalate`), executes the fix, verifies recovery, and stores the outcome.
6. **`rollback.py`**: A zero-dependency script running on the host laptop as an escape hatch.

---

## Quick Start

### 1. Set up Environment Variables
Clone this repository, copy `.env.example` to `.env` and fill in your **Gemini API Key**:

```bash
cp .env.example .env
```
Edit `.env` and configure:
```env
GEMINI_API_KEY=AIzaSy... # Your Google Gemini API Key
```

### 2. Boot the Stack
Build and launch all services with Docker Compose:

```bash
docker compose up --build
```

Verify that all five services boot successfully. 

---

## Live Demo Narrative Walkthrough

### Step 1: Normal Operations
- Navigate to Grafana: **`http://localhost:3001`** (bypasses login).
- Open the Hacker Portal UI: **`http://localhost:8000`** (this loads a glowing green retro hacker-themed terminal dashboard).
- The portal will show `SYS_HEALTH: OK`.

### Step 2: Trigger Synthetic CPU Chaos
Simulate an incident (e.g., thread starvation or unbounded work loop) by:
- Clicking the **"Crash Website CPU"** button on the Hacker Portal UI (at `http://localhost:8000`), OR
- Running this command in your host terminal:
  ```powershell
  curl.exe -X POST http://localhost:8000/chaos/cpu
  ```
- **Observe Grafana:** The **CPU Usage (Process)** panel will instantly spike to ~100%, and the **Chaos Active State** will transition to `CPU SPIKE CHAOS`.
- **Observe Hacker Portal:** The terminal log in the portal will start printing red warnings: `WARN: CPU core utilization is high` and status changes to `CPU_SPIKED`.
- **Wait 30s:** Prometheus evaluates the `HighCPU` alert rule. After 30 seconds of sustained high CPU usage, Prometheus fires the alert to Alertmanager, which immediately forwards it to the Agent webhook.

### Step 3: Watch the SRE Agent Remediate
Monitor the console output of the `agent` container. You will see the SRE remediation loop execute in real time:
1. **Webhook Notification:** Receives the firing alert with description and pattern `cpu_spike`.
2. **Precedent Retrieval:** Queries ChromaDB. It finds the seeded precedent: *"CPU spike after deploy, caused by unbounded thread pool. Fixed by restarting the service..."* with a similarity score.
3. **Gemini Reasoning:** Prompts Gemini with the current alert and retrieved precedent. Gemini reasons that a `restart` is the appropriate mitigation and outputs:
   - `action`: `restart`
   - `justification`: *"Retrieved precedent matches CPU spike symptoms, resolving via a simulated service restart."*
4. **Remediation Execution:** SRE Agent calls `/chaos/reset` on `sample-api` (simulating a container restart/remediation).
5. **Recovery Verification:** The agent polls `/health` and Prometheus metrics for 10s. It verifies that CPU has dropped to `< 80%` and health is `ok`.
6. **Compounding Memory Update:** The agent writes the new incident context, applied action (`restart`), and `success: true` back into the ChromaDB collection.

### Step 4: Verify Compounding Memory (The "Learning" Phase)
Trigger the CPU chaos endpoint a **second time**:
```bash
curl -X POST http://localhost:8000/chaos/cpu
```
- Let the alert fire again.
- Look at the Agent logs when the second alert arrives.
- **Key Observation:** Instead of just citing the initial seed data, the agent retrieves the **exact history record it created in Step 3**. It cites the similarity to the previous actual successful remediation, compounding its contextual experience.

---

## Standalone Manual Escape Hatch

If you are presenting on stage and the agent webhook does not fire in time (or you wish to reset the demo manually), run the zero-dependency rollback script:

```bash
python rollback.py
```
This sends an instant POST to `http://localhost:8000/chaos/reset` on the host, resetting all chaos states and restoring the dashboard to `HEALTHY`.
