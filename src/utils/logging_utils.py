import sys
from pathlib import Path
from loguru import logger
from config import settings


def setup_logging():
    """Configure Loguru logger with stdout and rotating file output."""
    logger.remove()  # Remove default handler

    # Console logging
    logger.add(
        sys.stdout,
        level=settings.LOG_LEVEL,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        colorize=True,
    )

    # File logging with rotation
    log_file_path = Path(settings.LOG_FILE)
    log_file_path.parent.mkdir(parents=True, exist_ok=True)

    logger.add(
        str(log_file_path),
        rotation="10 MB",
        retention="30 days",
        level="DEBUG" if settings.DEBUG else "INFO",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        encoding="utf-8",
        backtrace=True,
        diagnose=settings.DEBUG,
    )

    logger.info("Loguru logging initialized successfully.")
    return logger


# Initial default export
app_logger = setup_logging()
