import asyncio
import os
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_SERVICE_ROLE_KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")

from supabase import create_client

supabase = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)

async def main():
    try:
        # Pass dictionary credentials
        res = supabase.auth.sign_up({"email": "valid_email@example.com", "password": "Password123!"})
        print(f"Success with dict: {res}")
    except Exception as e:
        print(f"Error with dict: {e}")
        
    try:
        # Pass kwargs directly
        res = supabase.auth.sign_up(email="valid_email2@example.com", password="Password123!")
        print(f"Success with kwargs: {res}")
    except Exception as e:
        print(f"Error with kwargs: {e}")

if __name__ == "__main__":
    asyncio.run(main())
