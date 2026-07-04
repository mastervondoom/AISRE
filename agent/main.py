from fastapi import FastAPI, Request, BackgroundTasks
import memory
import reasoning
import remediation

app = FastAPI(title="SRE Remediation Agent")

# Initialize database on startup
@app.on_event("startup")
async def startup_event():
    print("="*60)
    print("SRE AGENT STARTING UP...")
    print("="*60)
    try:
        memory.init_db()
        print("[STARTUP] Memory (ChromaDB) successfully initialized and seeded.")
    except Exception as e:
        print(f"[STARTUP] ERROR initializing Memory: {e}")
        print("[STARTUP] SRE Agent starting anyway, will re-attempt DB connection on first webhook.")

def run_sre_remediation(alert_name: str, pattern: str, description: str):
    print("\n" + "="*80)
    print(f"[AGENT-BACKGROUND] STARTING REMEDIATION FOR: '{alert_name}'")
    print("="*80)
    print(f"[AGENT-BACKGROUND] Description: '{description}'")
    print(f"[AGENT-BACKGROUND] Pattern Label: '{pattern}'")
    print("-" * 50)
    
    # 1. Retrieve the most similar past incident from ChromaDB
    precedent = None
    try:
        precedent = memory.retrieve(description)
    except Exception as e:
        print(f"[AGENT-BACKGROUND] [ERROR] Failed to query ChromaDB: {e}")
        
    # 2. Reason about the fix using Gemini
    decision = None
    try:
        decision = reasoning.decide(description, precedent)
    except Exception as e:
        print(f"[AGENT-BACKGROUND] [ERROR] Reasoning failed: {e}")
        decision = {
            "action": "escalate",
            "justification": f"Gemini reasoning failed due to error: {e}. Escalating."
        }
        
    action = decision.get("action", "escalate")
    justification = decision.get("justification", "No justification provided.")
    
    # 3. Execute the remediation action
    success = False
    if action != "escalate":
        execution_ok = remediation.execute(action)
        
        # 4. Verify recovery
        if execution_ok:
            success = remediation.verify_recovery()
        else:
            success = False
    else:
        remediation.execute(action)  # Just logs escalation
        success = False
        
    # 5. Store the outcome back in the vector store for future incidents
    if action != "escalate":
        print("-" * 50)
        try:
            memory.store_outcome(description, action, success, pattern)
        except Exception as e:
            print(f"[AGENT-BACKGROUND] [ERROR] Failed to save incident to database: {e}")
    else:
        print("[AGENT-BACKGROUND] Escalation logged. Database outcome storage skipped.")
        
    print("="*80)
    print(f"[AGENT-BACKGROUND] REMEDIATION COMPLETE FOR: '{alert_name}'")
    print("="*80)
    print("""
================================================================================
          GCP PRODUCTION ENVIRONMENT MAPPING REFERENCE CARD
================================================================================
  Local Component              ===>  Google Cloud Production Service
  ------------------------------------------------------------------
  ChromaDB Vector Store        ===>  Vertex AI Vector Search
  Gemini 3.5 API               ===>  Gemini 3.5 Flash API
  Alertmanager Webhook         ===>  Cloud Pub/Sub + Eventarc
  Python Agent Orchestrator    ===>  Vertex AI Agent Engine / Cloud Workflows
  Docker Socket / chaos/reset  ===>  GKE Pod Restarts / Cloud Deploy Rollback
================================================================================
""")
    print("="*80 + "\n")

@app.post("/webhook")
async def receive_webhook(request: Request, background_tasks: BackgroundTasks):
    payload = await request.json()
    
    # Process alerts
    alerts = payload.get("alerts", [])
    if not alerts:
        print("[WEBHOOK] No alerts found in webhook payload.")
        return {"status": "no_alerts"}
        
    for alert in alerts:
        # We only handle firing alerts, ignoring resolved ones for the demo
        status = alert.get("status")
        if status != "firing":
            print(f"[WEBHOOK] Ignoring alert with status: {status}")
            continue
            
        labels = alert.get("labels", {})
        annotations = alert.get("annotations", {})
        
        alert_name = labels.get("alertname", "UnknownAlert")
        pattern = labels.get("pattern", "unknown")
        description = annotations.get("description", "No description provided.")
        
        print(f"[WEBHOOK] Received Alert '{alert_name}'. Queueing SRE remediation background task...")
        
        # Run SRE loop asynchronously in a background task
        background_tasks.add_task(run_sre_remediation, alert_name, pattern, description)
        
    return {"status": "queued"}
