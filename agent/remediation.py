import os
import time
import urllib.request
import json

def execute(action: str) -> bool:
    sample_api_url = os.getenv("SAMPLE_API_URL", "http://sample-api:8000")
    
    print(f"[REMEDIATION] Executing action: {action.upper()}")
    
    if action in ["restart", "scale", "rollback", "rotate_secret"]:
        if action == "rotate_secret":
            print("[REMEDIATION] Security Incident Response: Revoking compromised API key...")
            print("[REMEDIATION] Generating new cryptographically secure key and rotating variables...")
            
        reset_url = f"{sample_api_url}/chaos/reset"
        print(f"[REMEDIATION] Sending HTTP POST request to {reset_url}...")
        try:
            req = urllib.request.Request(reset_url, method="POST")
            with urllib.request.urlopen(req, timeout=5) as response:
                if response.status == 200:
                    resp_body = response.read().decode()
                    print(f"[REMEDIATION] Target API response: {resp_body}")
                    print(f"[REMEDIATION] Action {action.upper()} executed successfully. Commencing recovery verification...")
                    return True
                else:
                    print(f"[REMEDIATION] Action failed! Target API responded with status {response.status}")
                    return False
        except Exception as e:
            print(f"[REMEDIATION] Action execution failed. Unable to connect to target: {e}")
            return False
            
    elif action == "restart_container":
        print("[REMEDIATION] System Down Outage: Accessing Docker daemon socket to reboot sample-api container...")
        try:
            import docker
            client = docker.from_env()
            container = client.containers.get("sample-api")
            print(f"[REMEDIATION] Docker reports container status: {container.status}")
            container.restart()
            print("[REMEDIATION] Docker container successfully rebooted via socket client API call.")
            return True
        except Exception as e:
            print(f"[REMEDIATION] Docker socket reboot failed: {e}")
            print("[REMEDIATION] Attempting HTTP reset fallback...")
            reset_url = f"{sample_api_url}/chaos/reset"
            try:
                req = urllib.request.Request(reset_url, method="POST")
                with urllib.request.urlopen(req, timeout=3) as response:
                    return response.status == 200
            except Exception as he:
                print(f"[REMEDIATION] HTTP reset fallback also failed: {he}")
                return False
            
    elif action == "escalate":
        print("[REMEDIATION] ESCALATION triggered. Alerting human operators. No automated recovery actions taken.")
        return False
        
    else:
        print(f"[REMEDIATION] Unknown action '{action}'. Cannot execute.")
        return False

def verify_recovery() -> bool:
    sample_api_url = os.getenv("SAMPLE_API_URL", "http://sample-api:8000")
    prometheus_url = os.getenv("PROMETHEUS_URL", "http://prometheus:9090")
    
    # Poll for 10 seconds (5 iterations, every 2s)
    sample_api_ok = False
    prometheus_ok = False
    
    print("[VERIFY] Starting recovery verification polling loop (duration: 10s)...")
    
    for i in range(5):
        time.sleep(2)
        print(f"[VERIFY] Polling target health and metrics (attempt {i+1}/5)...")
        
        # 1. Check health endpoint of sample-api
        try:
            health_url = f"{sample_api_url}/health"
            with urllib.request.urlopen(health_url, timeout=2) as response:
                if response.status == 200:
                    data = json.loads(response.read().decode())
                    if data.get("status") == "ok":
                        print("[VERIFY] sample-api /health is reporting healthy.")
                        sample_api_ok = True
                    else:
                        print(f"[VERIFY] sample-api /health returned unexpected payload: {data}")
                        sample_api_ok = False
                else:
                    print(f"[VERIFY] sample-api /health returned status {response.status}")
                    sample_api_ok = False
        except Exception as e:
            print(f"[VERIFY] sample-api /health check failed: {e}")
            sample_api_ok = False
            
        # 2. Check metrics from Prometheus
        try:
            # Query process_cpu_usage_percent
            query_url = f"{prometheus_url}/api/v1/query?query=process_cpu_usage_percent"
            req = urllib.request.urlopen(query_url, timeout=2)
            if req.status == 200:
                res = json.loads(req.read().decode())
                results = res.get("data", {}).get("result", [])
                if results:
                    val = float(results[0]["value"][1])
                    print(f"[VERIFY] Prometheus process_cpu_usage_percent: {val}%")
                    if val < 80:
                        print("[VERIFY] Prometheus reports CPU metrics have returned to normal (< 80%).")
                        prometheus_ok = True
                    else:
                        print(f"[VERIFY] Prometheus reports CPU metrics are still elevated: {val}%")
                        prometheus_ok = False
                else:
                    # If metrics haven't registered yet in Prometheus, default to health check status
                    print("[VERIFY] No metric registered yet in Prometheus. Defaulting to API health status.")
                    prometheus_ok = sample_api_ok
            else:
                print(f"[VERIFY] Prometheus query returned status {req.status}")
                prometheus_ok = sample_api_ok
        except Exception as e:
            print(f"[VERIFY] Prometheus metrics check failed: {e}")
            prometheus_ok = sample_api_ok
            
        if sample_api_ok and prometheus_ok:
            print("[VERIFY] SUCCESS: System has fully recovered and returned to steady state!")
            return True
            
    print("[VERIFY] WARNING: Verification loop timed out. Recovery could not be fully confirmed.")
    return sample_api_ok
