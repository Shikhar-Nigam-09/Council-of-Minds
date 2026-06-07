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
    
    # Let's try multiple emails to see which ones are invalid
    emails = ["test1@gmail.com", "valid.user@gmail.com", "admin@company.com", "what@ever.com"]
    
    for email in emails:
        res = await client.post(
            f"{SUPABASE_URL}/auth/v1/signup",
            json={"email": email, "password": "Password123!"}
        )
        print(f"{email} -> {res.status_code}: {res.text}")

if __name__ == "__main__":
    asyncio.run(main())
