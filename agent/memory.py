import os
import uuid
import chromadb
from chromadb.api.types import EmbeddingFunction, Documents, Embeddings
import google.generativeai as genai
from seed_incidents import seed_collection

class GeminiEmbeddingFunction(EmbeddingFunction):
    def __init__(self, api_key: str):
        if not api_key:
            raise ValueError("GEMINI_API_KEY environment variable is not set!")
        genai.configure(api_key=api_key)
        self.model_name = "models/gemini-embedding-2"
        
    def __call__(self, input: Documents) -> Embeddings:
        embeddings = []
        for text in input:
            try:
                response = genai.embed_content(
                    model=self.model_name,
                    content=text,
                    task_type="retrieval_document"
                )
                embeddings.append(response['embedding'])
            except Exception as e:
                print(f"[MEMORY] Error calling Gemini Embedding API: {e}")
                # Fallback to a zero vector of size 768 in case of transient API errors
                embeddings.append([0.0] * 768)
        return embeddings

# Global database client and collection variables
client = None
collection = None

def init_db():
    global client, collection
    persist_dir = os.getenv("CHROMA_PERSIST_DIR", "./chroma_data")
    api_key = os.getenv("GEMINI_API_KEY")
    
    print(f"[MEMORY] Initializing ChromaDB persistent client at {persist_dir}...")
    client = chromadb.PersistentClient(path=persist_dir)
    
    embedding_func = GeminiEmbeddingFunction(api_key)
    
    print("[MEMORY] Getting or creating collection 'incidents_v3'...")
    collection = client.get_or_create_collection(
        name="incidents_v3",
        embedding_function=embedding_func,
        metadata={"hnsw:space": "cosine"}
    )
    
    # Run seed population if needed
    seed_collection(collection)

def retrieve(incident_text: str) -> dict:
    global collection
    if collection is None:
        init_db()
        
    print(f"[MEMORY] Querying memory for incident similarity: '{incident_text}'")
    results = collection.query(
        query_texts=[incident_text],
        n_results=1
    )
    
    # If no results found, return None
    if not results or not results["ids"] or not results["ids"][0]:
        print("[MEMORY] No precedents found in database.")
        return None
        
    # Extract the top result matching details
    doc_id = results["ids"][0][0]
    document = results["documents"][0][0]
    metadata = results["metadatas"][0][0]
    distance = results["distances"][0][0]  # cosine distance
    
    # Cosine similarity is 1.0 - distance
    similarity = 1.0 - distance
    
    print(f"[MEMORY] Top match found: ID={doc_id}, Distance={distance:.4f}, Cosine Similarity={similarity:.4f}")
    print(f"[MEMORY] Match Content: '{document}'")
    print(f"[MEMORY] Precedent Remediation: '{metadata.get('remediation')}' (Success: {metadata.get('success')})")
    
    return {
        "id": doc_id,
        "text": document,
        "remediation": metadata.get("remediation"),
        "success": metadata.get("success"),
        "distance": distance,
        "similarity": similarity
    }

def store_outcome(incident_text: str, remediation: str, success: bool, pattern: str = None):
    global collection
    if collection is None:
        init_db()
        
    new_id = f"incident_{uuid.uuid4().hex[:8]}"
    success_str = "true" if success else "false"
    
    if not pattern:
        pattern = "cpu_spike" if "CPU" in incident_text or "cpu" in incident_text else "latency_spike"
        
    print(f"[MEMORY] Saving new incident to vector store. ID={new_id}")
    print(f"[MEMORY] Text: '{incident_text}'")
    print(f"[MEMORY] Pattern: '{pattern}', Remediation applied: '{remediation}' (Success: {success_str})")
    
    collection.add(
        documents=[incident_text],
        metadatas=[{
            "pattern": pattern,
            "remediation": remediation,
            "success": success_str
        }],
        ids=[new_id]
    )
    print("[MEMORY] Incident outcome saved successfully.")
