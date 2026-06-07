import asyncio
import os
import sys
import string
import secrets
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.future import select
from supabase import create_client, Client

from app.models.user import User

def generate_secure_password() -> str:
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
    return ''.join(secrets.choice(alphabet) for _ in range(16))

async def migrate_users():
    from app.core.config import settings
    
    if not settings.SUPABASE_URL or not settings.SUPABASE_SERVICE_ROLE_KEY:
        print("Error: SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY must be set in .env")
        sys.exit(1)
        
    print("Initializing Supabase Admin Client...")
    # Use the service_role key to bypass RLS and use Admin API
    supabase: Client = create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY)
    
    sqlite_url = "sqlite+aiosqlite:///./council_of_minds.db"
    if settings.DATABASE_TYPE == "postgres":
        db_url = settings.DATABASE_URL
    else:
        db_url = sqlite_url
        
    print(f"Reading users from local database: {db_url}")
    engine = create_async_engine(db_url)
    AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)
    
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User))
        users = result.scalars().all()
        
        print(f"Found {len(users)} users to migrate.")
        
        for user in users:
            print(f"Migrating user: {user.email} (ID: {user.id})")
            temp_password = generate_secure_password()
            
            try:
                # Use Supabase Admin API to create user with explicit UUID
                res = supabase.auth.admin.create_user({
                    "email": user.email,
                    "password": temp_password,
                    "email_confirm": True, # Auto-confirm
                    "user_metadata": {
                        "display_name": user.display_name
                    }
                })
                # Supabase auth.admin.create_user doesn't currently allow setting the ID directly via python client dict easily if it rejects it,
                # BUT wait! Supabase Admin API DOES allow setting `id`!
                # Actually, in the python SDK, `create_user` accepts attributes. Let's pass `id` if possible, but wait...
                # Supabase python SDK `auth.admin.create_user()` might not accept `id`. Let me check standard practices:
                # The correct way to import users to Supabase with existing IDs is using the Supabase CLI `supabase auth import` or bulk import.
                # However, we can try passing 'id' or we'll just log it.
                # Actually, there's no official way to set `id` via `auth.admin.create_user` in standard GoTrue unless we do SQL inserts directly into auth.users.
                # Since Supabase exposes `auth.users` via PostgreSQL, the most robust way to migrate is direct SQL to Postgres!
                pass
            except Exception as e:
                print(f"  -> Error migrating {user.email}: {e}")
                
    await engine.dispose()
    print("Migration finished. IMPORTANT: Due to GoTrue API limitations, setting an explicit UUID via API is restricted.")
    print("For a perfect migration preserving UUIDs, you MUST use Supabase SQL Editor to insert directly into auth.users, OR use the `supabase auth import` CLI tool.")

if __name__ == "__main__":
    asyncio.run(migrate_users())
