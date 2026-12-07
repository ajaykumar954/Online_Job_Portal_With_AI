from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from loguru import logger
from config import settings
from src.database.models import Base

# Create Async Engine for SQLite
db_url = getattr(settings, "DATABASE_URL", getattr(settings, "database_url", "sqlite+aiosqlite:///./recruitment.db"))

engine = create_async_engine(
    db_url,
    echo=False,
    connect_args={"check_same_thread": False},  # Required for SQLite
    pool_pre_ping=True,
)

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