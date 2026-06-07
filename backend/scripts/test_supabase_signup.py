import asyncio
import os
import sys
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_SERVICE_ROLE_KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")

from supabase import create_client

supabase = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)

async def main():
    try:
        print("Testing signup with dictionary (legacy):")
        # Legacy syntax (often fails or parses incorrectly in 2.x)
        res = supabase.auth.sign_up({
            "email": "test1@gmail.com",
            "password": "Password123!"
        })
        print(f"Success: {res}")
    except Exception as e:
        print(f"Error (legacy): {e}")
        
    try:
        print("\nTesting signup with kwargs (2.x standard):")
        # Standard 2.x syntax
        res2 = supabase.auth.sign_up({"email": "test1@gmail.com", "password": "Password123!"})
        print(f"Success: {res2}")
    except Exception as e:
        print(f"Error (kwargs): {e}")

if __name__ == "__main__":
    asyncio.run(main())
