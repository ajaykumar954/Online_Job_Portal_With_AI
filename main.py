import sys
from pathlib import Path
import uvicorn
from loguru import logger
from config import settings
from src.utils.logging_utils import app_logger

# Ensure root directory is in sys.path
root_dir = Path(__file__).resolve().parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))


def main():
    """RecruitIQ application entry point."""
    logger.info("Initializing RecruitIQ System...")
    logger.info(f"Host: {settings.HOST}:{settings.PORT}")
    logger.info(f"Database: {settings.DATABASE_URL}")
    logger.info(f"AI Model: {settings.EMBEDDING_MODEL}")
    logger.info(f"NLP Model: {settings.SPACY_MODEL}")

    # Ensure required runtime folders exist
    settings.ensure_directories()

    # Start Uvicorn server
    uvicorn.run(
        "src.api.app:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=False,  # Set to False for stable runtime execution
        log_level="info",
        access_log=True,
    )


if __name__ == "__main__":
    main()
