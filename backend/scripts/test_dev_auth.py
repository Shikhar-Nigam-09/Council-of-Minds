import asyncio
import httpx

async def main():
    async with httpx.AsyncClient(base_url="http://127.0.0.1:8000") as client:
        print("Testing Registration...")
        res = await client.post(
            "/api/v1/auth/register",
            json={"email": "devtest@local.host", "password": "Password123!", "display_name": "Dev Test"}
        )
        print(f"Register [{res.status_code}]: {res.text}")
        
        print("\nTesting Login...")
        res = await client.post(
            "/api/v1/auth/login",
            json={"email": "devtest@local.host", "password": "Password123!"}
        )
        print(f"Login [{res.status_code}]: {res.text}")
        
        print("\nTesting Token...")
        res = await client.post(
            "/api/v1/auth/token",
            data={"username": "devtest@local.host", "password": "Password123!"}
        )
        print(f"Token [{res.status_code}]: {res.text}")
        token_data = res.json()
        token = token_data.get("access_token")
        
        print("\nTesting Protected Endpoint (GET /api/v1/users/me)...")
        res = await client.get(
            "/api/v1/users/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        print(f"Protected Endpoint [{res.status_code}]: {res.text}")
        
        print("\nTesting Protected Endpoint without token...")
        res = await client.get("/api/v1/users/me")
        print(f"Protected Endpoint No Token [{res.status_code}]: {res.text}")

if __name__ == "__main__":
    asyncio.run(main())
