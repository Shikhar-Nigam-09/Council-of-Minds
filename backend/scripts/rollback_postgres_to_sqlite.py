import asyncio
import os
import sys
from pathlib import Path

# Add backend directory to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.future import select
from sqlalchemy import text

from app.models.user import User
from app.models.preference import UserPreference
from app.models.document import UploadedDocument, DocumentChunk
from app.models.question import Question, AgentOutput, ConfidenceScore
from app.models.answer import FinalAnswer

async def rollback():
    from app.core.config import settings
    
    sqlite_url = "sqlite+aiosqlite:///./council_of_minds.db"
    
    postgres_url = settings.DATABASE_URL
    if not postgres_url.startswith("postgresql"):
        print("Error: DATABASE_URL in settings must be postgresql+asyncpg for rollback to run.")
        sys.exit(1)
        
    print(f"Rolling back from {postgres_url} to {sqlite_url}")
    
    sqlite_engine = create_async_engine(sqlite_url)
    postgres_engine = create_async_engine(postgres_url)
    
    SqliteSession = async_sessionmaker(sqlite_engine, expire_on_commit=False)
    PostgresSession = async_sessionmaker(postgres_engine, expire_on_commit=False)
    
    async with SqliteSession() as sqlite_session, PostgresSession() as pg_session:
        models = [
            User,
            UserPreference,
            UploadedDocument,
            DocumentChunk,
            Question,
            AgentOutput,
            FinalAnswer,
            ConfidenceScore
        ]
        
        # 1. Delete all rows in SQLite (in reverse order)
        for model in reversed(models):
            print(f"Clearing {model.__tablename__} in SQLite...")
            await sqlite_session.execute(text(f'DELETE FROM {model.__tablename__};'))
        await sqlite_session.commit()
        
        # 2. Copy data
        for model in models:
            print(f"Copying {model.__tablename__}...")
            result = await pg_session.execute(select(model))
            rows = result.scalars().all()
            
            for row in rows:
                pg_session.expunge(row)
                sqlite_session.add(row)
                
            await sqlite_session.commit()
            print(f"  -> Copied {len(rows)} rows for {model.__tablename__}.")
            
    await sqlite_engine.dispose()
    await postgres_engine.dispose()
    print("Rollback complete!")

if __name__ == "__main__":
    asyncio.run(rollback())
