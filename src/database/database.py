from pathlib import Path
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from loguru import logger
from config import settings
from src.database.models import Base


def _normalize_db_url(raw_url: str) -> str:
    """Normalize Render/PostgreSQL or SQLite URLs for SQLAlchemy async drivers."""
    if raw_url.startswith("postgres://"):
        return raw_url.replace("postgres://", "postgresql+asyncpg://", 1)
    if raw_url.startswith("postgresql://") and "+asyncpg" not in raw_url:
        return raw_url.replace("postgresql://", "postgresql+asyncpg://", 1)
    return raw_url


raw_db_url = getattr(settings, "DATABASE_URL", getattr(settings, "database_url", "sqlite+aiosqlite:///./recruitment.db"))
db_url = _normalize_db_url(raw_db_url)

# Ensure directory exists for file-backed SQLite databases
if db_url.startswith("sqlite") and ":///" in db_url:
    sqlite_path = db_url.split(":///", 1)[1]
    if sqlite_path and sqlite_path != ":memory:":
        Path(sqlite_path).parent.mkdir(parents=True, exist_ok=True)

engine_kwargs = {
    "echo": False,
    "pool_pre_ping": True,
}
if db_url.startswith("sqlite"):
    engine_kwargs["connect_args"] = {"check_same_thread": False}

engine = create_async_engine(db_url, **engine_kwargs)

# Async Session Factory
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


async def init_database() -> None:
    """Initialize database tables asynchronously on startup."""
    try:
        logger.info(f"Initializing database at: {db_url}")
        async with engine.begin() as conn:
            # Create all tables if they don't exist
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Database initialized and tables verified successfully.")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise e


async def close_database() -> None:
    """Dispose of engine connections on application shutdown."""
    logger.info("Disposing database connections.")
    await engine.dispose()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency for providing an async database session per request."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()