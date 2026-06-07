import time
import subprocess
import requests
import sys

def test_performance():
    print("Starting uvicorn...")
    start_time = time.time()
    
    # Start the server
    process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--port", "8000"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True
    )
    
    startup_time = 0
    while True:
        line = process.stdout.readline()
        if not line:
            break
        print(f"SERVER: {line.strip()}")
        if "Application startup complete" in line:
            startup_time = time.time() - start_time
            print(f"\n=> Startup complete in {startup_time:.2f} seconds\n")
            break
            
    # Allow a moment for everything to settle
    time.sleep(1)

    print("Logging in to get token...")
    res = requests.post("http://127.0.0.1:8000/api/v1/auth/token", data={
        "username": "test@example.com",
        "password": "password123"
    })
    token = res.json().get("access_token")
    headers = {"Authorization": f"Bearer {token}"}
    
    print("Testing First Retrieval (should load SentenceTransformer)...")
    t0 = time.time()
    res = requests.post(
        "http://127.0.0.1:8000/api/v1/questions/ask",
        headers=headers,
        json={
            "question": "What is the capital of France?",
            "weights": {
                "logical": 20,
                "rational": 20,
                "practical": 20,
                "spiritual": 20,
                "skeptical": 20
            }
        }
    )
    first_retrieval = time.time() - t0
    print(f"=> First retrieval completed in {first_retrieval:.2f} seconds")
    
    print("Testing Subsequent Retrieval (should use loaded model / cache)...")
    t1 = time.time()
    res2 = requests.post(
        "http://127.0.0.1:8000/api/v1/questions/ask",
        headers=headers,
        json={
            "question": "Who wrote Hamlet?",
            "weights": {
                "logical": 20,
                "rational": 20,
                "practical": 20,
                "spiritual": 20,
                "skeptical": 20
            }
        }
    )
    second_retrieval = time.time() - t1
    print(f"=> Subsequent retrieval completed in {second_retrieval:.2f} seconds")
    
    print("\nShutting down server...")
    process.terminate()
    process.wait()

    # Generate Performance Report data
    print("\n--- PERFORMANCE SUMMARY ---")
    print(f"Startup Time: {startup_time:.2f}s")
    print(f"First Retrieval: {first_retrieval:.2f}s")
    print(f"Subsequent Retrieval: {second_retrieval:.2f}s")

if __name__ == "__main__":
    test_performance()
