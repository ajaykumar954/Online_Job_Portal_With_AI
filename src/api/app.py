"""FastAPI application factory and configuration."""

import asyncio
from contextlib import asynccontextmanager
from typing import Dict, Any

from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from loguru import logger
import uvicorn

from config import settings
from src.database.database import init_database, close_database, db_utils
from src.models.schemas import ErrorResponse


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("Starting AI Recruitment System...")
    
    try:
        # Initialize database
        await init_database()
        logger.info("Database initialized successfully")
        
        # Initialize AI models (if needed)
        from src.agents.job_description_agent import job_description_agent
        await job_description_agent.initialize()
        logger.info("AI models initialized successfully")
        
        logger.info("Application startup completed")
        
    except Exception as e:
        logger.error(f"Error during startup: {e}")
        raise
    
    yield
    
    # Shutdown
    logger.info("Shutting down AI Recruitment System...")
    
    try:
        await close_database()
        logger.info("Database connections closed")
        
    except Exception as e:
        logger.error(f"Error during shutdown: {e}")
    
    logger.info("Application shutdown completed")


def create_app() -> FastAPI:
    """Create and configure FastAPI application."""
    
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Multi-agentic AI system for automated recruitment and candidate matching",
        docs_url="/docs" if settings.debug else None,
        redoc_url="/redoc" if settings.debug else None,
        lifespan=lifespan
    )
    
    # Add middleware
    setup_middleware(app)
    
    # Add exception handlers
    setup_exception_handlers(app)
    
    # Include routers
    setup_routes(app)
    
    return app


def setup_middleware(app: FastAPI) -> None:
    """Set up application middleware."""
    
    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"] if settings.debug else ["http://localhost:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Gzip compression
    app.add_middleware(GZipMiddleware, minimum_size=1000)
    
    # Request logging middleware
    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        start_time = asyncio.get_event_loop().time()
        
        # Log request
        logger.info(f"Request: {request.method} {request.url}")
        
        try:
            response = await call_next(request)
            
            # Log response
            process_time = asyncio.get_event_loop().time() - start_time
            logger.info(
                f"Response: {response.status_code} - {process_time:.3f}s"
            )
            
            # Add timing header
            response.headers["X-Process-Time"] = str(process_time)
            
            return response
            
        except Exception as e:
            process_time = asyncio.get_event_loop().time() - start_time
            logger.error(f"Request failed: {str(e)} - {process_time:.3f}s")
            raise


def setup_exception_handlers(app: FastAPI) -> None:
    """Set up global exception handlers."""
    
    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        """Handle HTTP exceptions."""
        logger.warning(f"HTTP {exc.status_code}: {exc.detail}")
        
        return JSONResponse(
            status_code=exc.status_code,
            content=ErrorResponse(
                error=exc.detail,
                detail=f"HTTP {exc.status_code} error occurred"
            ).dict()
        )
    
    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        """Handle request validation errors."""
        logger.warning(f"Validation error: {exc.errors()}")
        
        return JSONResponse(
            status_code=422,
            content=ErrorResponse(
                error="Validation Error",
                detail=str(exc.errors())
            ).dict()
        )
    
    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        """Handle general exceptions."""
        logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
        
        return JSONResponse(
            status_code=500,
            content=ErrorResponse(
                error="Internal Server Error",
                detail="An unexpected error occurred" if not settings.debug else str(exc)
            ).dict()
        )


def setup_routes(app: FastAPI) -> None:
    """Set up application routes."""
    
    # Include API routers
    from src.api.routes import job_descriptions, candidates, matching
    
    app.include_router(job_descriptions.router)
    app.include_router(candidates.router)
    app.include_router(matching.router)
    
    # Health check endpoint
    @app.get("/health")
    async def health_check() -> Dict[str, Any]:
        """Health check endpoint."""
        try:
            # Check database health
            db_healthy = await db_utils.health_check()
            
            # Get system stats
            table_counts = await db_utils.get_table_counts()
            
            return {
                "status": "healthy" if db_healthy else "unhealthy",
                "version": settings.app_version,
                "database": {
                    "status": "connected" if db_healthy else "disconnected",
                    "tables": table_counts
                },
                "environment": "development" if settings.debug else "production"
            }
            
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                "status": "unhealthy",
                "error": str(e)
            }
    
    # System status endpoint
    @app.get("/status")
    async def system_status() -> Dict[str, Any]:
        """Get detailed system status."""
        try:
            # Get database stats
            table_counts = await db_utils.get_table_counts()
            
            return {
                "application": {
                    "name": settings.app_name,
                    "version": settings.app_version,
                    "debug": settings.debug
                },
                "database": {
                    "url": settings.database_url.split("://")[0] + "://***",
                    "tables": table_counts
                },
                "configuration": {
                    "max_concurrent_cvs": settings.max_concurrent_cvs,
                    "batch_size": settings.batch_size,
                    "match_threshold": settings.match_threshold
                }
            }
            
        except Exception as e:
            logger.error(f"Status check failed: {e}")
            raise HTTPException(status_code=500, detail="Failed to get system status")
    
    # Root endpoint
    @app.get("/")
    async def root() -> Dict[str, str]:
        """Root endpoint."""
        return {
            "message": f"Welcome to {settings.app_name}",
            "version": settings.app_version,
            "docs": "/docs" if settings.debug else "Documentation not available in production"
        }


# For development server
if __name__ == "__main__":
    app = create_app()
    uvicorn.run(
        app,
        host=settings.host,
        port=settings.port,
        log_level=settings.log_level.lower(),
        reload=settings.debug
    )