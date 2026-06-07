import time
import subprocess
import requests
import sys
import uuid
import os

BASE_URL = "http://127.0.0.1:8000"

def wait_for_server():
    for _ in range(30):
        try:
            res = requests.get(f"{BASE_URL}/api/v1/health")
            if res.status_code == 200:
                print("Server is up!")
                return True
        except:
            pass
        time.sleep(1)
    return False

def test_e2e():
    print("=== STARTING FINAL E2E VALIDATION ===")
    
    # 1. Start Server
    print("\n[1] Starting Uvicorn Server...")
    log_file = open("uvicorn_e2e.log", "w")
    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--port", "8000"],
        stdout=log_file,
        stderr=subprocess.STDOUT,
        env=env
    )
    
    if not wait_for_server():
        print("FAILED: Server did not start.")
        process.terminate()
        return

    try:
        # 2. Authentication & DB Persistence
        print("\n[2] Testing Authentication & Database Persistence...")
        test_email = f"e2e_{uuid.uuid4()}@example.com"
        test_pass = "secure_password_123"
        
        # Register
        res = requests.post(f"{BASE_URL}/api/v1/auth/register", json={
            "email": test_email,
            "password": test_pass,
            "display_name": "E2E User"
        })
        assert res.status_code == 201, f"Registration failed: {res.text}"
        user_id = res.json()["user_id"]
        print("  [PASS] Registration successful (PostgreSQL + Passlib)")
        
        # Login
        res = requests.post(f"{BASE_URL}/api/v1/auth/token", data={
            "username": test_email,
            "password": test_pass
        })
        assert res.status_code == 200, f"Login failed: {res.text}"
        token = res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        print("  [PASS] Login & JWT generation successful")
        
        # Protected Route
        res = requests.get(f"{BASE_URL}/api/v1/preferences", headers=headers)
        assert res.status_code == 200, "Protected route failed"
        print("  [PASS] Protected route access successful")
        
        # 3. RAG Pipeline
        print("\n[3] Testing RAG Pipeline (Upload & Indexing)...")
        # Create a dummy text document
        dummy_text = "The Council of Minds is a multi-agent AI system. It uses LangChain and FAISS. It was built by a senior engineer."
        with open("e2e_dummy.txt", "w") as f:
            f.write(dummy_text)
            
        with open("e2e_dummy.txt", "rb") as f:
            files = {"file": ("e2e_dummy.txt", f, "text/plain")}
            res = requests.post(f"{BASE_URL}/api/v1/documents/upload", headers=headers, files=files)
            assert res.status_code == 202, f"Upload failed: {res.text}"
            doc_id = res.json()["document_id"]
            print(f"  [PASS] Document upload successful (ID: {doc_id})")
            
        # Wait for indexing to complete
        print("  - Waiting for background chunking & embedding...")
        indexed = False
        for _ in range(20):
            res = requests.get(f"{BASE_URL}/api/v1/documents", headers=headers)
            assert res.status_code == 200, f"GET /documents failed: {res.text}"
            docs = res.json()["documents"]
            doc = next((d for d in docs if d["document_id"] == doc_id), None)
            if doc and doc["status"] == "indexed":
                indexed = True
                print(f"  [PASS] Document indexed successfully! (Chunks: {doc['chunk_count']})")
                break
            time.sleep(2)
        assert indexed, "Document indexing timed out or failed"

        # 4. Agent Pipeline & Retrieval
        print("\n[4] Testing Council of Minds Pipeline...")
        t0 = time.time()
        res = requests.post(
            f"{BASE_URL}/api/v1/questions/ask",
            headers=headers,
            json={
                "question": "What is the Council of Minds system?",
                "weights": {
                    "logical": 20,
                    "rational": 20,
                    "practical": 20,
                    "spiritual": 20,
                    "skeptical": 20
                }
            }
        )
        assert res.status_code == 200, f"Ask Question failed: {res.text}"
        data = res.json()
        print(f"  [PASS] Pipeline executed in {time.time()-t0:.2f}s")
        
        # Validate Components
        agents = [a["agent_name"] for a in data["agent_outputs"]]
        print(f"  [PASS] Agents Ran: {', '.join(agents)}")
        assert len(agents) == 5, "Missing agents"
        
        print("  [PASS] Aggregator synthesis present")
        assert "final_answer" in data and "text" in data["final_answer"]
        
        print(f"  [PASS] Challenger critique present (Risk: {data['challenger']['risk_level']})")
        assert "risk_level" in data["challenger"]
        
        print(f"  [PASS] FAISS Retrieval present (Sources: {len(data['sources'])})")
        
        print(f"  [PASS] Confidence Engine present (Score: {data['confidence']['score']})")

        print("\n=== ALL E2E TESTS PASSED SUCCESSFULLY ===")
        
    except AssertionError as e:
        print(f"\n[FAIL] E2E TEST FAILED: {str(e)}")
        print("\n--- Uvicorn Logs ---")
        try:
            log_file.flush()
            with open("uvicorn_e2e.log", "r") as log_f:
                print(log_f.read()[-2000:])
        except Exception:
            pass
    finally:
        print("\nCleaning up...")
        if os.path.exists("e2e_dummy.txt"):
            os.remove("e2e_dummy.txt")
        process.terminate()
        process.wait()

if __name__ == "__main__":
    test_e2e()
