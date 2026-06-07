import asyncio
import os
import httpx
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_ANON_KEY = os.environ.get("SUPABASE_ANON_KEY")

async def main():
    print(f"URL: {SUPABASE_URL}")
    client = httpx.AsyncClient(
        headers={
            "apikey": SUPABASE_ANON_KEY,
            "Authorization": f"Bearer {SUPABASE_ANON_KEY}",
            "Content-Type": "application/json"
        }
    )
    
    # Let's hit the GoTrue API directly to see what happens
    res = await client.post(
        f"{SUPABASE_URL}/auth/v1/signup",
        json={"email": "testuser99@gmail.com", "password": "Password123!"}
    )
    
    print(f"Status Code: {res.status_code}")
    print(f"Response Body: {res.text}")

if __name__ == "__main__":
    asyncio.run(main())
