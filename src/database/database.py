from pathlib import Path
from typing import AsyncGenerator
from sqlalchemy import text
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


async def _ensure_schema_columns(conn) -> None:
    """Idempotently add new portal columns to existing tables without losing data."""
    column_migrations = {
        "job_descriptions": [
            ("recruiter_id", "INTEGER"),
            ("company_id", "INTEGER"),
            ("company_name", "VARCHAR(255)"),
            ("location", "VARCHAR(255)"),
            ("salary_range", "VARCHAR(150)"),
            ("employment_type", "VARCHAR(80)"),
            ("work_mode", "VARCHAR(80)"),
            ("experience_level", "VARCHAR(50)"),
            ("status", "VARCHAR(50) NOT NULL DEFAULT 'ACTIVE'"),
        ],
        "interview_invitations": [
            ("application_id", "INTEGER"),
            ("recruiter_id", "INTEGER"),
            ("candidate_user_id", "INTEGER"),
            ("candidate_response", "VARCHAR(50) DEFAULT 'PENDING'"),
            ("candidate_response_note", "TEXT"),
        ],
    }

    if db_url.startswith("sqlite"):
        for table_name, cols in column_migrations.items():
            res = await conn.execute(text(f"PRAGMA table_info({table_name})"))
            existing_cols = {row[1] for row in res.fetchall()}
            for col_name, col_def in cols:
                if col_name not in existing_cols:
                    await conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_def}"))
                    logger.info(f"Migrated SQLite table '{table_name}': added column '{col_name}'")

        # Ensure interview_invitations.candidate_id is nullable in existing SQLite DBs
        inv_info = (await conn.execute(text("PRAGMA table_info(interview_invitations)"))).fetchall()
        cand_col = next((r for r in inv_info if r[1] == "candidate_id"), None)
        if cand_col and cand_col[3] == 1:  # notnull == 1
            logger.info("Migrating SQLite table 'interview_invitations' to allow nullable candidate_id...")
            await conn.execute(text("PRAGMA foreign_keys=OFF"))
            await conn.execute(text("""
                CREATE TABLE interview_invitations_new (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    candidate_id INTEGER REFERENCES candidates(id) ON DELETE CASCADE,
                    job_description_id INTEGER NOT NULL REFERENCES job_descriptions(id) ON DELETE CASCADE,
                    application_id INTEGER REFERENCES applications(id) ON DELETE CASCADE,
                    recruiter_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    candidate_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    email VARCHAR(255) NOT NULL,
                    subject VARCHAR(255) NOT NULL,
                    body TEXT NOT NULL,
                    interview_type VARCHAR(50) NOT NULL DEFAULT 'technical',
                    status VARCHAR(50) NOT NULL DEFAULT 'DRAFT',
                    candidate_response VARCHAR(50) DEFAULT 'PENDING',
                    candidate_response_note TEXT,
                    scheduled_at DATETIME,
                    created_at DATETIME NOT NULL
                )
            """))
            await conn.execute(text("""
                INSERT INTO interview_invitations_new (
                    id, candidate_id, job_description_id, application_id, recruiter_id,
                    candidate_user_id, email, subject, body, interview_type, status,
                    candidate_response, candidate_response_note, scheduled_at, created_at
                )
                SELECT
                    id, candidate_id, job_description_id, application_id, recruiter_id,
                    candidate_user_id, email, subject, body, interview_type, status,
                    candidate_response, candidate_response_note, scheduled_at, created_at
                FROM interview_invitations
            """))
            await conn.execute(text("DROP TABLE interview_invitations"))
            await conn.execute(text("ALTER TABLE interview_invitations_new RENAME TO interview_invitations"))
            await conn.execute(text("PRAGMA foreign_keys=ON"))
            logger.info("Migrated 'interview_invitations' successfully.")
    else:
        for table_name, cols in column_migrations.items():
            for col_name, col_def in cols:
                await conn.execute(
                    text(f"ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS {col_name} {col_def}")
                )
        try:
            await conn.execute(text("ALTER TABLE interview_invitations ALTER COLUMN candidate_id DROP NOT NULL"))
        except Exception:
            pass


async def init_database() -> None:
    """Initialize database tables and apply non-destructive migrations on startup."""
    try:
        logger.info(f"Initializing database at: {db_url}")
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
            await _ensure_schema_columns(conn)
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
