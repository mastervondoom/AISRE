import os
import json
import google.generativeai as genai

def decide(alert_description: str, precedent: dict = None) -> dict:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY environment variable is not set!")
    
    genai.configure(api_key=api_key)
    
    # Format the precedent information nicely for the LLM prompt
    if precedent:
        precedent_info = (
            f"Description: {precedent['text']}\n"
            f"Remediation Applied: {precedent['remediation']}\n"
            f"Was Successful: {precedent['success']}\n"
            f"Similarity Score: {precedent['similarity']:.4f}\n"
        )
    else:
        precedent_info = "No similar past incidents found in memory."
        
    prompt = f"""
You are an autonomous SRE (Site Reliability Engineer) remediation agent.
Analyze the incoming alert and choose the most effective remediation from the available action space.

CURRENT ALERT:
{alert_description}

RETRIEVED PRECEDENT:
{precedent_info}

AVAILABLE ACTION SPACE:
1. "restart" - Restarts the sample-api container (simulation). Use if the incident is a CPU spike, thread pool starvation, or if the precedent recommending restart was successful.
2. "scale" - Scales the API service (simulation). Use if the incident is a latency spike or timeout, or if the precedent recommending scale was successful.
3. "rollback" - Rolls back to the previous stable release. Use if the incident is OOM, memory leak, or deployment-related.
4. "rotate_secret" - Rotates exposed secrets/API keys. Use if the incident is a credential/secret leak or security alert, or if the precedent recommending rotate_secret was successful.
5. "restart_container" - Performs an infrastructure-level Docker reboot of a dead container. Use if the target container/process is completely offline, unresponsive, or down.
6. "escalate" - Escalates to human on-call. Use if no precedent is relevant, previous attempts failed, or if the incident is unknown.

Your decision should heavily prioritize the retrieved precedent IF the precedent was successful (Was Successful: true) and has high similarity.

You MUST respond with a JSON object containing the following keys:
- "action": Must be exactly one of: "restart", "scale", "rollback", "rotate_secret", "restart_container", "escalate"
- "justification": A concise, one-sentence SRE-focused explanation of why this action was selected.

Output JSON format only:
"""
    
    print("[REASONING] Prompting Gemini for remediation decision...")
    model = genai.GenerativeModel("models/gemini-3.5-flash")
    
    response = model.generate_content(
        prompt,
        generation_config={
            "response_mime_type": "application/json",
            "temperature": 0.1
        }
    )
    
    try:
        decision = json.loads(response.text.strip())
        print(f"[REASONING] Gemini Decision: '{decision.get('action')}'")
        print(f"[REASONING] Justification: {decision.get('justification')}")
        return decision
    except Exception as e:
        print(f"[REASONING] Error parsing Gemini JSON response: {e}")
        print(f"[REASONING] Raw response: {response.text}")
        # Return fallback decision
        return {
            "action": "escalate",
            "justification": "Failed to parse SRE agent decision. Escalating to human operator."
        }
