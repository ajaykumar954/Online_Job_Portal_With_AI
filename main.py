"""Main application entry point for AI Recruitment System."""

import asyncio
import uvicorn
from pathlib import Path
from loguru import logger

from config import settings
from src.api.app import create_app
from src.database.database import init_database


async def setup_application():
    """Initialize application components."""
    logger.info("Starting AI Recruitment System...")
    
    # Initialize database
    await init_database()
    logger.info("Database initialized successfully")
    
    # Create necessary directories
    Path("./logs").mkdir(exist_ok=True)
    Path("./data").mkdir(exist_ok=True)
    Path("./data/uploads").mkdir(exist_ok=True)
    Path("./data/cvs").mkdir(exist_ok=True)
    Path("./data/temp").mkdir(exist_ok=True)
    
    logger.info("Application setup completed")


def main():
    """Main application entry point."""
    # Configure logging
    logger.add(
        settings.log_file,
        rotation="10 MB",
        retention="7 days",
        level=settings.log_level,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {name}:{function}:{line} | {message}"
    )
    
    # Setup application
    asyncio.run(setup_application())
    
    # Create FastAPI app
    app = create_app()
    
    # Run the application
    uvicorn.run(
        app,
        host=settings.host,
        port=settings.port,
        log_level=settings.log_level.lower(),
        reload=settings.debug
    )


if __name__ == "__main__":
    main()