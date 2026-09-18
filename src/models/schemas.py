from datetime import datetime
from enum import Enum
from typing import List, Dict, Optional, Any
from pydantic import BaseModel, ConfigDict, EmailStr, Field


# --- Enums ---
class ExperienceLevel(str, Enum):
    FRESHER = "FRESHER"
    JUNIOR = "JUNIOR"
    MID = "MID"
    SENIOR = "SENIOR"


class ProcessingStatus(str, Enum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class ShortlistStatus(str, Enum):
    SHORTLISTED = "SHORTLISTED"
    REJECTED = "REJECTED"
    PENDING = "PENDING"
    REVIEW = "REVIEW"


class InterviewType(str, Enum):
    TECHNICAL = "technical"
    BEHAVIORAL = "behavioral"
    FINAL = "final"


class InterviewStatus(str, Enum):
    DRAFT = "DRAFT"
    SENT = "SENT"
    CANCELLED = "CANCELLED"
    COMPLETED = "COMPLETED"


# --- Candidate Sub-Schemas ---
class ContactInfo(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    linkedin: Optional[str] = None
    github: Optional[str] = None
    portfolio: Optional[str] = None


class WorkExperience(BaseModel):
    title: Optional[str] = None
    company: Optional[str] = None
    duration: Optional[str] = None
    years: Optional[float] = 0.0
    description: Optional[str] = None


class Education(BaseModel):
    degree: Optional[str] = None
    institution: Optional[str] = None
    year: Optional[str] = None
    field_of_study: Optional[str] = None


class Certification(BaseModel):
    name: str
    issuer: Optional[str] = None
    year: Optional[str] = None


class CategorizedSkills(BaseModel):
    technical: List[str] = Field(default_factory=list)
    soft: List[str] = Field(default_factory=list)
    domain: List[str] = Field(default_factory=list)
    tools: List[str] = Field(default_factory=list)
    languages: List[str] = Field(default_factory=list)


# --- Job Requirements & Job Description ---
class JobRequirements(BaseModel):
    required_skills: List[str] = Field(default_factory=list)
    preferred_skills: List[str] = Field(default_factory=list)
    categorized_skills: CategorizedSkills = Field(default_factory=CategorizedSkills)
    min_experience_years: float = 0.0
    max_experience_years: Optional[float] = None
    experience_level: ExperienceLevel = ExperienceLevel.MID
    education_required: Optional[str] = None
    certifications_required: List[str] = Field(default_factory=list)
    responsibilities: List[str] = Field(default_factory=list)
    location: Optional[str] = None
    employment_type: Optional[str] = "Full-time"
    remote_work: Optional[str] = "On-site"
    salary_range: Optional[str] = None


class StructuredJobDescription(BaseModel):
    id: Optional[int] = None
    title: str
    summary: Optional[str] = None
    description: str
    requirements: JobRequirements = Field(default_factory=JobRequirements)
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class JobDescriptionCreate(BaseModel):
    title: str
    description: str


class JobDescriptionUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None


class JobDescriptionResponse(BaseModel):
    id: int
    title: str
    description: str
    structured_data: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class JobDescriptionUpload(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None


# --- Candidate Schemas ---
class CandidateProfile(BaseModel):
    id: Optional[int] = None
    name: Optional[str] = None
    contact_info: ContactInfo = Field(default_factory=ContactInfo)
    skills: List[str] = Field(default_factory=list)
    categorized_skills: CategorizedSkills = Field(default_factory=CategorizedSkills)
    work_experience: List[WorkExperience] = Field(default_factory=list)
    total_experience_years: float = 0.0
    experience_level: ExperienceLevel = ExperienceLevel.FRESHER
    education: List[Education] = Field(default_factory=list)
    certifications: List[Certification] = Field(default_factory=list)
    summary: Optional[str] = None
    raw_text: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class CandidateResponse(BaseModel):
    id: int
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    file_name: str
    file_path: str
    structured_data: Dict[str, Any] = Field(default_factory=dict)
    processing_status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CVUploadResponse(BaseModel):
    candidate_id: int
    name: Optional[str] = None
    email: Optional[str] = None
    file_name: str
    processing_status: str
    message: str
    profile: Optional[CandidateProfile] = None


# --- Matching & Score Schemas ---
class ScoreBreakdown(BaseModel):
    skills_score: float
    experience_score: float
    education_score: float
    additional_score: float
    semantic_similarity: float
    skills_weight: float = 0.4
    experience_weight: float = 0.3
    education_weight: float = 0.2
    additional_weight: float = 0.1


class MatchResult(BaseModel):
    id: Optional[int] = None
    job_description_id: int
    candidate_id: int
    total_score: float
    score_breakdown: ScoreBreakdown
    explanation: str
    recommendations: List[str] = Field(default_factory=list)
    matched_skills: List[str] = Field(default_factory=list)
    missing_skills: List[str] = Field(default_factory=list)
    candidate_name: Optional[str] = None
    candidate_email: Optional[str] = None
    candidate_experience_years: Optional[float] = None
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class MatchResultsResponse(BaseModel):
    job_id: int
    job_title: str
    total_matches: int
    average_score: float
    results: List[MatchResult] = Field(default_factory=list)


# --- Shortlisting Schemas ---
class ShortlistingCriteria(BaseModel):
    min_score: float = 60.0
    required_skills_filter: Optional[List[str]] = None
    min_experience_years: Optional[float] = None
    status: Optional[ShortlistStatus] = ShortlistStatus.SHORTLISTED


class ShortlistEntry(BaseModel):
    id: int
    job_description_id: int
    candidate_id: int
    candidate_name: Optional[str] = None
    candidate_email: Optional[str] = None
    candidate_skills: List[str] = Field(default_factory=list)
    candidate_experience_years: Optional[float] = 0.0
    rank: int
    score: float
    status: str
    notes: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ShortlistUpdate(BaseModel):
    status: Optional[str] = None
    notes: Optional[str] = None


# --- Interview Schemas ---
class InterviewInvitationCreate(BaseModel):
    candidate_id: int
    job_description_id: int
    interview_type: InterviewType = InterviewType.TECHNICAL
    scheduled_at: Optional[datetime] = None
    custom_notes: Optional[str] = None


class InterviewInvitation(BaseModel):
    id: int
    candidate_id: int
    job_description_id: int
    candidate_name: Optional[str] = None
    job_title: Optional[str] = None
    email: str
    subject: str
    body: str
    interview_type: str
    status: str
    scheduled_at: Optional[datetime] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class InterviewUpdate(BaseModel):
    status: Optional[str] = None
    scheduled_at: Optional[datetime] = None
    subject: Optional[str] = None
    body: Optional[str] = None


# --- Batch & Dashboard Schemas ---
class ProcessingBatch(BaseModel):
    id: int
    batch_type: str
    total_items: int
    processed_items: int
    status: str
    created_at: datetime
    completed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class DashboardStatsResponse(BaseModel):
    total_jobs: int
    total_candidates: int
    total_matches: int
    shortlisted_candidates: int
    scheduled_interviews: int
    recent_jobs: List[JobDescriptionResponse] = Field(default_factory=list)
    recent_candidates: List[CandidateResponse] = Field(default_factory=list)


class ErrorResponse(BaseModel):
    detail: str
    code: Optional[str] = None
    field_errors: Optional[Dict[str, List[str]]] = None
