import asyncio
import os
import httpx
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_ANON_KEY = os.environ.get("SUPABASE_ANON_KEY")

async def main():
    client = httpx.AsyncClient(
        headers={
            "apikey": SUPABASE_ANON_KEY,
            "Authorization": f"Bearer {SUPABASE_ANON_KEY}",
            "Content-Type": "application/json"
        }
    )
    
    # Let's hit the GoTrue API directly
    res = await client.post(
        f"{SUPABASE_URL}/auth/v1/signup",
        json={"email": "test1@gmail.com", "password": "Password123!"}
    )
    
    print(f"Status Code: {res.status_code}")
    print(f"Response Body: {res.text}")

if __name__ == "__main__":
    asyncio.run(main())
