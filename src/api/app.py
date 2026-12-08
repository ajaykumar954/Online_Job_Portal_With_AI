from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from loguru import logger

from config import settings
from src.utils.logging_utils import app_logger
from src.database.database import init_database, close_database, engine
from src.api.routes.job_descriptions import router as jobs_router
from src.api.routes.candidates import router as candidates_router
from src.api.routes.matching import router as matching_router
from src.api.routes.shortlisting import router as shortlisting_router
from src.api.routes.interviews import router as interviews_router
from src.api.routes.dashboard import router as dashboard_router
from src.api.routes.auth import router as auth_router
from src.api.routes.jobs_discovery import router as jobs_discovery_router
from src.api.routes.candidate_portal import router as candidate_portal_router
from src.api.routes.recruiter_portal import router as recruiter_portal_router
from src.api.routes.notifications import router as notifications_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle: setup DB on startup and close connections on exit."""
    logger.info("Starting RecruitIQ application lifecycle...")
    settings.ensure_directories()
    await init_database()
    logger.info("RecruitIQ backend is ready to accept requests.")
    yield
    logger.info("Shutting down RecruitIQ backend...")
    await close_database()
    logger.info("Cleanup completed.")


def create_app() -> FastAPI:
    """Factory creating configured FastAPI instance."""
    app = FastAPI(
        title="RecruitIQ — AI-Powered Recruitment System",
        description="Autonomous recruitment and candidate matching system with explainable AI evaluation.",
        version="1.0.0",
        docs_url="/docs" if settings.DEBUG else None,
        redoc_url="/redoc" if settings.DEBUG else None,
        openapi_url="/openapi.json" if settings.DEBUG else None,
        lifespan=lifespan,
    )

    # CORS Middleware
    allowed_origins = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "*",  # Permissive for local dev environments
    ]

    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Validation Exception Handler
    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        logger.warning(f"Validation error on {request.method} {request.url.path}: {exc.errors()}")
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={"detail": "Validation error in request payload", "errors": exc.errors()},
        )

    # Generic Exception Handler
    @app.exception_handler(Exception)
    async def generic_exception_handler(request: Request, exc: Exception):
        logger.exception(f"Unhandled exception during {request.method} {request.url.path}: {exc}")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "An internal server error occurred.", "message": str(exc)},
        )

    # Root & Health Endpoints
    frontend_dist_dir = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
    frontend_index_file = frontend_dist_dir / "index.html"
    frontend_assets_dir = frontend_dist_dir / "assets"

    if frontend_assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(frontend_assets_dir)), name="frontend-assets")

    @app.get("/", tags=["System"])
    async def root(request: Request):
        accept = request.headers.get("accept", "")
        if "text/html" in accept and frontend_index_file.exists():
            return FileResponse(str(frontend_index_file))
        return {
            "message": "Welcome to RecruitIQ",
            "version": "1.0.0",
            "status": "running",
            "tagline": "Smarter Hiring. Better Talent."
        }

    @app.get("/health", tags=["System"])
    async def health_check():
        db_status = "connected"
        try:
            async with engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
        except Exception as e:
            logger.error(f"Health check database connection test failed: {e}")
            db_status = f"disconnected: {str(e)}"
            return JSONResponse(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                content={"status": "unhealthy", "database": db_status},
            )

        return {
            "status": "healthy",
            "database": db_status,
            "version": "1.0.0",
        }

    # Register Route Handlers
    app.include_router(auth_router)
    app.include_router(jobs_discovery_router)
    app.include_router(candidate_portal_router)
    app.include_router(recruiter_portal_router)
    app.include_router(notifications_router)
    app.include_router(jobs_router)
    app.include_router(candidates_router)
    app.include_router(matching_router)
    app.include_router(shortlisting_router)
    app.include_router(interviews_router)
    app.include_router(dashboard_router)

    return app


app = create_app()
