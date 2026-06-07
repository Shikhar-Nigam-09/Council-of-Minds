import logging
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.pool import NullPool
from sqlalchemy.orm import DeclarativeBase
from app.core.config import settings

logger = logging.getLogger("council_of_minds.database")

connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    # SQLite check_same_thread=False is needed when using async database sessions across threads
    connect_args["check_same_thread"] = False
    # Set a busy timeout of 10 seconds to fail fast and prevent deadlocks on write locks
    connect_args["timeout"] = 10.0
elif settings.DATABASE_URL.startswith("postgresql+asyncpg"):
    # PgBouncer Transaction Mode requires statement caching to be disabled in asyncpg
    connect_args["statement_cache_size"] = 0

logger.info(f"Initializing Async Database Engine with URL: {settings.DATABASE_URL}")

# Create asynchronous engine for PostgreSQL with connection pooling
engine_kwargs = {
    "echo": False,  # Set to True for SQL query logging in development
    "future": True,
    "connect_args": connect_args
}

if settings.DATABASE_URL.startswith("postgresql+asyncpg"):
    engine_kwargs.update({
        "poolclass": NullPool,
    })

engine = create_async_engine(settings.DATABASE_URL, **engine_kwargs)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False
)

class Base(DeclarativeBase):
    pass

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency injection helper for database sessions in FastAPI routes."""
    logger.info("Database dependency: Opening new async session")
    async with AsyncSessionLocal() as session:
        try:
            yield session
            logger.info("Database dependency: Session operation succeeded")
        except Exception as e:
            logger.error(f"Database dependency: Session error occurred: {e}", exc_info=True)
            raise
        finally:
            await session.close()
            logger.info("Database dependency: Session closed successfully")
