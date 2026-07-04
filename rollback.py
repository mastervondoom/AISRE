import urllib.request
import sys

def rollback():
    print("=" * 60)
    print("SRE MANUAL ROLLBACK ESCAPE HATCH ACTIVATED")
    print("=" * 60)
    print("Sending reset signal to http://localhost:8000/chaos/reset...")
    try:
        req = urllib.request.Request("http://localhost:8000/chaos/reset", method="POST")
        with urllib.request.urlopen(req, timeout=5) as response:
            if response.status == 200:
                print("SUCCESS: Chaos reset command executed successfully.")
                print(response.read().decode())
            else:
                print(f"FAILED: Received response status {response.status}")
                sys.exit(1)
    except Exception as e:
        print(f"ERROR: Could not connect to sample-api. Details: {e}")
        sys.exit(1)

if __name__ == "__main__":
    rollback()
