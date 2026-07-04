SEED_INCIDENTS = [
    {
        "id": "cpu_spike_precedent",
        "document": "High CPU usage on sample-api. CPU usage is 85%, exceeding 80% for 30 seconds. Process CPU usage is elevated due to a busy loop or heavy processing thread.",
        "metadata": {
            "pattern": "cpu_spike",
            "remediation": "restart",
            "success": "true"
        }
    },
    {
        "id": "latency_spike_precedent",
        "document": "High response latency on sample-api. p95 latency is 600ms, exceeding 500ms for 30 seconds. System is slow to respond, possibly due to a downstream dependency or artificial sleep middleware.",
        "metadata": {
            "pattern": "latency_spike",
            "remediation": "scale",
            "success": "true"
        }
    },
    {
        "id": "memory_leak_precedent",
        "document": "Container out of memory alert. Memory usage on sample-api is at 95% and rising, indicating a slow memory leak in the cache processor.",
        "metadata": {
            "pattern": "memory_leak",
            "remediation": "rollback",
            "success": "true"
        }
    },
    {
        "id": "gateway_timeout_precedent",
        "document": "API Gateway timeout error due to connection pool exhaustion. Escalated to on-call engineer.",
        "metadata": {
            "pattern": "gateway_timeout",
            "remediation": "escalate",
            "success": "false"
        }
    },
    {
        "id": "secret_leak_precedent",
        "document": "A sensitive Google Gemini API key has been exposed in public logs. API key leak detected on sample-api. Resolved by rotating credentials and resetting active leak.",
        "metadata": {
            "pattern": "secret_leak",
            "remediation": "rotate_secret",
            "success": "true"
        }
    },
    {
        "id": "service_down_precedent",
        "document": "Service sample-api is completely down. Endpoint sample-api is unreachable. The container process has likely crashed. Resolved by restarting container via Docker SDK.",
        "metadata": {
            "pattern": "service_down",
            "remediation": "restart_container",
            "success": "true"
        }
    }
]

def seed_collection(collection):
    print("[MEMORY] Checking if collection needs to be seeded...")
    count = collection.count()
    if count == 0:
        print(f"[MEMORY] Collection is empty. Seeding {len(SEED_INCIDENTS)} mock incidents...")
        documents = [item["document"] for item in SEED_INCIDENTS]
        metadatas = [item["metadata"] for item in SEED_INCIDENTS]
        ids = [item["id"] for item in SEED_INCIDENTS]
        collection.add(
            documents=documents,
            metadatas=metadatas,
            ids=ids
        )
        print("[MEMORY] Seeding complete!")
    else:
        print(f"[MEMORY] Collection already contains {count} items. Skipping seeding.")
