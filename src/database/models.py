"""SQLAlchemy ORM models for the recruitment system."""

from datetime import datetime
from typing import List, Optional
from sqlalchemy import (
    Column, Integer, String, Text, Float, Boolean, DateTime, 
    ForeignKey, JSON, Enum as SQLEnum, Index
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, Mapped
from sqlalchemy.sql import func

from src.models.schemas import ProcessingStatus, InterviewStatus, ExperienceLevel

Base = declarative_base()


class TimestampMixin:
    """Mixin for timestamp fields."""
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)


class JobDescription(Base, TimestampMixin):
    """Job description model."""
    __tablename__ = "job_descriptions"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False, index=True)
    raw_description = Column(Text, nullable=False)
    structured_data = Column(JSON, nullable=False)
    
    # Extracted fields for easier querying
    experience_level = Column(SQLEnum(ExperienceLevel), nullable=True, index=True)
    location = Column(String(255), nullable=True, index=True)
    remote_work = Column(Boolean, default=False, index=True)
    salary_range = Column(String(100), nullable=True)
    
    # Relationships
    match_results: Mapped[List["MatchResult"]] = relationship(
        "MatchResult", back_populates="job_description", cascade="all, delete-orphan"
    )
    shortlists: Mapped[List["Shortlist"]] = relationship(
        "Shortlist", back_populates="job_description", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<JobDescription(id={self.id}, title='{self.title}')>"


class Candidate(Base, TimestampMixin):
    """Candidate model."""
    __tablename__ = "candidates"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    email = Column(String(255), nullable=True, index=True)
    phone = Column(String(50), nullable=True)
    cv_file_path = Column(String(500), nullable=False)
    structured_data = Column(JSON, nullable=False)
    
    # Extracted fields for easier querying
    total_experience_years = Column(Float, default=0.0, index=True)
    location = Column(String(255), nullable=True, index=True)
    current_job_title = Column(String(255), nullable=True, index=True)
    
    # Processing status
    processing_status = Column(
        SQLEnum(ProcessingStatus), 
        default=ProcessingStatus.PENDING, 
        index=True
    )
    processing_error = Column(Text, nullable=True)
    
    # Relationships
    match_results: Mapped[List["MatchResult"]] = relationship(
        "MatchResult", back_populates="candidate", cascade="all, delete-orphan"
    )
    shortlists: Mapped[List["Shortlist"]] = relationship(
        "Shortlist", back_populates="candidate", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Candidate(id={self.id}, name='{self.name}')>"


class MatchResult(Base, TimestampMixin):
    """Match result model."""
    __tablename__ = "match_results"

    id = Column(Integer, primary_key=True, index=True)
    job_description_id = Column(Integer, ForeignKey("job_descriptions.id"), nullable=False)
    candidate_id = Column(Integer, ForeignKey("candidates.id"), nullable=False)
    
    # Scores
    total_score = Column(Float, nullable=False, index=True)
    skills_score = Column(Float, nullable=False)
    experience_score = Column(Float, nullable=False)
    education_score = Column(Float, nullable=False)
    additional_score = Column(Float, nullable=False)
    
    # Detailed breakdown
    score_breakdown = Column(JSON, nullable=False)
    explanation = Column(Text, nullable=False)
    recommendations = Column(JSON, nullable=True)
    matched_skills = Column(JSON, nullable=True)
    missing_skills = Column(JSON, nullable=True)
    
    # Relationships
    job_description: Mapped["JobDescription"] = relationship(
        "JobDescription", back_populates="match_results"
    )
    candidate: Mapped["Candidate"] = relationship(
        "Candidate", back_populates="match_results"
    )

    # Indexes for performance
    __table_args__ = (
        Index('idx_match_job_candidate', 'job_description_id', 'candidate_id'),
        Index('idx_match_score', 'total_score'),
    )

    def __repr__(self):
        return f"<MatchResult(id={self.id}, score={self.total_score})>"


class Shortlist(Base, TimestampMixin):
    """Shortlist model."""
    __tablename__ = "shortlists"

    id = Column(Integer, primary_key=True, index=True)
    job_description_id = Column(Integer, ForeignKey("job_descriptions.id"), nullable=False)
    candidate_id = Column(Integer, ForeignKey("candidates.id"), nullable=False)
    match_result_id = Column(Integer, ForeignKey("match_results.id"), nullable=True)
    
    rank = Column(Integer, nullable=False, index=True)
    match_score = Column(Float, nullable=False, index=True)
    status = Column(SQLEnum(ProcessingStatus), default=ProcessingStatus.PENDING, index=True)
    notes = Column(Text, nullable=True)
    
    # Relationships
    job_description: Mapped["JobDescription"] = relationship(
        "JobDescription", back_populates="shortlists"
    )
    candidate: Mapped["Candidate"] = relationship(
        "Candidate", back_populates="shortlists"
    )
    match_result: Mapped[Optional["MatchResult"]] = relationship("MatchResult")
    interview_invitations: Mapped[List["InterviewInvitation"]] = relationship(
        "InterviewInvitation", back_populates="shortlist", cascade="all, delete-orphan"
    )

    # Indexes for performance
    __table_args__ = (
        Index('idx_shortlist_job_rank', 'job_description_id', 'rank'),
        Index('idx_shortlist_job_candidate', 'job_description_id', 'candidate_id'),
    )

    def __repr__(self):
        return f"<Shortlist(id={self.id}, rank={self.rank}, score={self.match_score})>"


class InterviewInvitation(Base, TimestampMixin):
    """Interview invitation model."""
    __tablename__ = "interview_invitations"

    id = Column(Integer, primary_key=True, index=True)
    shortlist_id = Column(Integer, ForeignKey("shortlists.id"), nullable=False)
    
    # Email details
    subject = Column(String(500), nullable=False)
    content = Column(Text, nullable=False)
    recipient_email = Column(String(255), nullable=False, index=True)
    
    # Interview details
    interview_type = Column(String(50), default="video")
    proposed_dates = Column(JSON, nullable=True)
    
    # Status tracking
    status = Column(SQLEnum(InterviewStatus), default=InterviewStatus.DRAFT, index=True)
    sent_at = Column(DateTime, nullable=True, index=True)
    response_received = Column(Boolean, default=False, index=True)
    response_data = Column(JSON, nullable=True)
    
    # Relationships
    shortlist: Mapped["Shortlist"] = relationship(
        "Shortlist", back_populates="interview_invitations"
    )

    def __repr__(self):
        return f"<InterviewInvitation(id={self.id}, status='{self.status}')>"


class ProcessingBatch(Base, TimestampMixin):
    """Processing batch model."""
    __tablename__ = "processing_batches"

    id = Column(Integer, primary_key=True, index=True)
    batch_name = Column(String(255), nullable=False, index=True)
    
    # Processing details
    total_cvs = Column(Integer, nullable=False)
    processed_cvs = Column(Integer, default=0)
    failed_cvs = Column(Integer, default=0)
    
    # Status
    status = Column(SQLEnum(ProcessingStatus), default=ProcessingStatus.PENDING, index=True)
    started_at = Column(DateTime, default=func.now())
    completed_at = Column(DateTime, nullable=True)
    
    # Configuration
    job_description_ids = Column(JSON, nullable=True)
    processing_config = Column(JSON, nullable=True)
    
    # Error tracking
    error_message = Column(Text, nullable=True)
    error_details = Column(JSON, nullable=True)

    @property
    def progress_percentage(self) -> float:
        """Calculate processing progress percentage."""
        if self.total_cvs == 0:
            return 0.0
        return round((self.processed_cvs / self.total_cvs) * 100, 2)

    def __repr__(self):
        return f"<ProcessingBatch(id={self.id}, name='{self.batch_name}', status='{self.status}')>"


class SystemLog(Base, TimestampMixin):
    """System log model for audit trail."""
    __tablename__ = "system_logs"

    id = Column(Integer, primary_key=True, index=True)
    level = Column(String(20), nullable=False, index=True)  # INFO, WARNING, ERROR
    message = Column(Text, nullable=False)
    module = Column(String(100), nullable=True, index=True)
    function = Column(String(100), nullable=True)
    
    # Context data
    user_id = Column(String(100), nullable=True, index=True)
    session_id = Column(String(100), nullable=True, index=True)
    request_id = Column(String(100), nullable=True, index=True)
    
    # Additional data
    metadata = Column(JSON, nullable=True)
    
    # Performance tracking
    execution_time = Column(Float, nullable=True)
    memory_usage = Column(Integer, nullable=True)

    def __repr__(self):
        return f"<SystemLog(id={self.id}, level='{self.level}', message='{self.message[:50]}...')>"


class ModelCache(Base, TimestampMixin):
    """Model cache for storing embeddings and processed results."""
    __tablename__ = "model_cache"

    id = Column(Integer, primary_key=True, index=True)
    cache_key = Column(String(255), nullable=False, unique=True, index=True)
    cache_type = Column(String(50), nullable=False, index=True)  # embedding, similarity, etc.
    
    # Cached data
    data = Column(JSON, nullable=False)
    
    # Metadata
    model_version = Column(String(100), nullable=True)
    input_hash = Column(String(64), nullable=True, index=True)
    
    # Expiry
    expires_at = Column(DateTime, nullable=True, index=True)
    access_count = Column(Integer, default=0)
    last_accessed = Column(DateTime, default=func.now())

    def __repr__(self):
        return f"<ModelCache(id={self.id}, key='{self.cache_key}', type='{self.cache_type}')>"


# Create indexes for better performance
def create_indexes(engine):
    """Create additional indexes for performance optimization."""
    from sqlalchemy import text
    
    with engine.connect() as conn:
        # Full-text search indexes (if supported by database)
        try:
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_job_description_fts 
                ON job_descriptions USING gin(to_tsvector('english', raw_description))
            """))
        except Exception:
            pass  # Not all databases support full-text search
        
        # Composite indexes for common queries
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_candidate_experience_location 
            ON candidates(total_experience_years, location)
        """))
        
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_match_job_score 
            ON match_results(job_description_id, total_score DESC)
        """))
        
        conn.commit()