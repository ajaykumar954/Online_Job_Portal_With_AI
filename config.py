"""Configuration management for AI Recruitment System."""

import os
from pathlib import Path
from typing import Optional, List
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings with environment variable support."""
    
    # Application
    app_name: str = "AI Recruitment System"
    app_version: str = "1.0.0"
    debug: bool = Field(default=False, env="DEBUG")
    
    # Server
    host: str = Field(default="0.0.0.0", env="HOST")
    port: int = Field(default=8000, env="PORT")
    
    # Database
    database_url: str = Field(default="sqlite+aiosqlite:///./recruitment.db", env="DATABASE_URL")
    
    # AI Models
    embedding_model: str = Field(default="all-MiniLM-L6-v2", env="EMBEDDING_MODEL")
    llm_model: str = Field(default="microsoft/DialoGPT-medium", env="LLM_MODEL")
    spacy_model: str = Field(default="en_core_web_sm", env="SPACY_MODEL")
    
    # Processing
    max_concurrent_cvs: int = Field(default=10, env="MAX_CONCURRENT_CVS")
    batch_size: int = Field(default=50, env="BATCH_SIZE")
    
    # Matching
    match_threshold: float = Field(default=0.8, env="MATCH_THRESHOLD")
    skills_weight: float = Field(default=0.4, env="SKILLS_WEIGHT")
    experience_weight: float = Field(default=0.3, env="EXPERIENCE_WEIGHT")
    education_weight: float = Field(default=0.2, env="EDUCATION_WEIGHT")
    additional_weight: float = Field(default=0.1, env="ADDITIONAL_WEIGHT")
    
    # Email
    smtp_server: str = Field(default="smtp.gmail.com", env="SMTP_SERVER")
    smtp_port: int = Field(default=587, env="SMTP_PORT")
    smtp_username: Optional[str] = Field(default=None, env="SMTP_USERNAME")
    smtp_password: Optional[str] = Field(default=None, env="SMTP_PASSWORD")
    from_email: str = Field(default="noreply@airecruitment.com", env="FROM_EMAIL")
    
    # File Storage
    upload_dir: Path = Field(default=Path("./data/uploads"), env="UPLOAD_DIR")
    cv_dir: Path = Field(default=Path("./data/cvs"), env="CV_DIR")
    temp_dir: Path = Field(default=Path("./data/temp"), env="TEMP_DIR")
    
    # Logging
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    log_file: Optional[str] = Field(default="./logs/app.log", env="LOG_FILE")
    
    # Security
    secret_key: str = Field(default="your-secret-key-change-in-production", env="SECRET_KEY")
    access_token_expire_minutes: int = Field(default=30, env="ACCESS_TOKEN_EXPIRE_MINUTES")
    
    # Performance
    enable_caching: bool = Field(default=True, env="ENABLE_CACHING")
    cache_ttl: int = Field(default=3600, env="CACHE_TTL")  # 1 hour
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Create directories if they don't exist
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.cv_dir.mkdir(parents=True, exist_ok=True)
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        
        # Create logs directory
        if self.log_file:
            Path(self.log_file).parent.mkdir(parents=True, exist_ok=True)


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get application settings."""
    return settings