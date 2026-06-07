import asyncio
import os
import traceback
from dotenv import load_dotenv

load_dotenv()

from supabase import create_client

supabase = create_client(os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_SERVICE_ROLE_KEY"))

async def main():
    try:
        res = supabase.auth.sign_up({"email": "test555@gmail.com", "password": "Password123!"})
        print(f"Success: {res}")
    except Exception as e:
        print("EXCEPTION CAUGHT:")
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())
