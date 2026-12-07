from pathlib import Path
from typing import Optional, Any
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # App Settings
    DEBUG: bool = True
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DATABASE_URL: str = "sqlite+aiosqlite:///./recruitment.db"

    # AI & NLP Settings
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    SPACY_MODEL: str = "en_core_web_sm"
    LIGHTWEIGHT_MODE: bool = False
    MAX_CONCURRENT_CVS: int = 10
    BATCH_SIZE: int = 50

    # Matching Weights (must sum to 1.0)
    SKILLS_WEIGHT: float = 0.4
    EXPERIENCE_WEIGHT: float = 0.3
    EDUCATION_WEIGHT: float = 0.2
    ADDITIONAL_WEIGHT: float = 0.1
    MATCH_THRESHOLD: float = 0.8

    # Directories
    UPLOAD_DIR: str = "./data/uploads"
    CV_DIR: str = "./data/cvs"
    TEMP_DIR: str = "./data/temp"

    # Logging & Security
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "./logs/app.log"
    CACHE_TTL: int = 3600
    SECRET_KEY: str = "change-this-in-production-secret-key-32chars"

    # SMTP Email Configuration
    SMTP_ENABLED: bool = False
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: int = 587
    SMTP_USERNAME: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    SMTP_FROM: Optional[str] = "recruitment@example.com"

    # Convenient lowercase properties to prevent case-sensitivity attribute errors
    @property
    def database_url(self) -> str:
        return self.DATABASE_URL

    @property
    def debug(self) -> bool:
        return self.DEBUG

    @property
    def log_level(self) -> str:
        return self.LOG_LEVEL

    @property
    def log_file(self) -> str:
        return self.LOG_FILE

    @property
    def host(self) -> str:
        return self.HOST

    @property
    def port(self) -> int:
        return self.PORT

    def __getattr__(self, name: str) -> Any:
        # Case-insensitive attribute fallback
        upper = name.upper()
        if upper in self.__dict__:
            return self.__dict__[upper]
        return super().__getattr__(name)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    def ensure_directories(self) -> None:
        """Ensure all storage and log directories exist."""
        for dir_path in [self.UPLOAD_DIR, self.CV_DIR, self.TEMP_DIR, Path(self.LOG_FILE).parent]:
            Path(dir_path).mkdir(parents=True, exist_ok=True)


settings = Settings()
settings.ensure_directories()
