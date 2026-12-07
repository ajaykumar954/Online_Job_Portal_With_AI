"""Logging configuration for the AI Recruitment System."""

import sys
from pathlib import Path
from loguru import logger
from config import settings


def setup_logging():
    """Configure logging for the application."""
    log_level = getattr(settings, "LOG_LEVEL", getattr(settings, "log_level", "INFO"))
    log_file = getattr(settings, "LOG_FILE", getattr(settings, "log_file", "./logs/app.log"))

    # Remove default handler
    logger.remove()

    # Console handler with colors
    logger.add(
        sys.stdout,
        level=log_level,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
               "<level>{level: <8}</level> | "
               "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
               "<level>{message}</level>",
        colorize=True
    )

    # File handler
    log_path = Path(log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    logger.add(
        str(log_path),
        level=log_level,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} | {message}",
        rotation="10 MB",
        retention="30 days",
        compression="zip"
    )

    return logger


# Initialize logging
app_logger = setup_logging()