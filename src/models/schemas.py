from datetime import datetime
from enum import Enum
from typing import List, Dict, Optional, Any
from pydantic import BaseModel, ConfigDict, EmailStr, Field


# --- Enums ---
class ExperienceLevel(str, Enum):
    FRESHER = "FRESHER"
    ENTRY = "ENTRY"
    JUNIOR = "JUNIOR"
    MID = "MID"
    SENIOR = "SENIOR"
    LEAD = "LEAD"
    EXECUTIVE = "EXECUTIVE"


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
    job_title: Optional[str] = None
    company: Optional[str] = None
    duration: Optional[str] = None
    duration_months: Optional[int] = None
    is_current: Optional[bool] = False
    years: Optional[float] = 0.0
    description: Optional[str] = None

    model_config = ConfigDict(extra="ignore")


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

    def get_all_skills(self) -> List[str]:
        """Return all skills as a flat list."""
        all_skills = self.technical + self.soft + self.domain + self.tools + self.languages
        return list(dict.fromkeys(all_skills))


class SkillList(list):
    """Custom list subclass providing .get_all_skills() for compatibility."""
    def get_all_skills(self) -> List[str]:
        return list(self)


# --- Job Requirements & Job Description ---
class JobRequirements(BaseModel):
    required_skills: Any = Field(default_factory=SkillList)
    preferred_skills: Any = Field(default_factory=SkillList)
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

    def __init__(self, **data):
        super().__init__(**data)
        if isinstance(self.required_skills, list) and not isinstance(self.required_skills, SkillList):
            self.required_skills = SkillList(self.required_skills)
        if isinstance(self.preferred_skills, list) and not isinstance(self.preferred_skills, SkillList):
            self.preferred_skills = SkillList(self.preferred_skills)


class StructuredJobDescription(BaseModel):
    id: Optional[int] = None
    title: str
    summary: Optional[str] = None
    description: Optional[str] = None
    requirements: JobRequirements = Field(default_factory=JobRequirements)
    location: Optional[str] = None
    employment_type: Optional[str] = None
    remote_work: Optional[Any] = None
    salary_range: Optional[str] = None
    responsibilities: List[str] = Field(default_factory=list)
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True, extra="ignore")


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
    skills: Any = Field(default_factory=list)
    categorized_skills: CategorizedSkills = Field(default_factory=CategorizedSkills)
    work_experience: List[WorkExperience] = Field(default_factory=list)
    total_experience_years: float = 0.0
    experience_level: ExperienceLevel = ExperienceLevel.FRESHER
    education: List[Education] = Field(default_factory=list)
    certifications: List[Certification] = Field(default_factory=list)
    projects: List[Dict[str, Any]] = Field(default_factory=list)
    summary: Optional[str] = None
    raw_text: Optional[str] = None
    cv_file_path: Optional[str] = None

    model_config = ConfigDict(from_attributes=True, extra="ignore")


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
    semantic_similarity: float = 0.0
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
    max_candidates: Optional[int] = None
    required_skills_filter: Optional[List[str]] = None
    min_experience_years: Optional[float] = None
    status: Optional[ShortlistStatus] = ShortlistStatus.SHORTLISTED

    model_config = ConfigDict(extra="ignore")


class ShortlistEntry(BaseModel):
    id: Optional[int] = None
    job_description_id: int
    candidate_id: int
    candidate_name: Optional[str] = None
    candidate_email: Optional[str] = None
    candidate_skills: List[str] = Field(default_factory=list)
    candidate_experience_years: Optional[float] = 0.0
    rank: int
    score: Optional[float] = 0.0
    match_score: Optional[float] = 0.0
    status: Optional[Any] = "SHORTLISTED"
    notes: Optional[str] = None
    created_at: Optional[datetime] = None

    def __init__(self, **data):
        super().__init__(**data)
        if self.match_score and not self.score:
            self.score = self.match_score
        elif self.score and not self.match_score:
            self.match_score = self.score

    model_config = ConfigDict(from_attributes=True, extra="ignore")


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


# ==============================================================================
# Two-Sided Job Portal Schemas (Auth, Profiles, Resumes, Applications, Alerts)
# ==============================================================================

class UserRole(str, Enum):
    CANDIDATE = "candidate"
    RECRUITER = "recruiter"


class ApplicationStatus(str, Enum):
    APPLIED = "APPLIED"
    UNDER_REVIEW = "UNDER_REVIEW"
    SHORTLISTED = "SHORTLISTED"
    INTERVIEW_SCHEDULED = "INTERVIEW_SCHEDULED"
    SELECTED = "SELECTED"
    REJECTED = "REJECTED"
    WITHDRAWN = "WITHDRAWN"


class CandidateRegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=255)
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    phone: Optional[str] = None
    location: Optional[str] = None
    preferred_role: Optional[str] = None
    preferred_location: Optional[str] = None


class RecruiterRegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=255)
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    company_name: str = Field(min_length=2, max_length=255)
    company_website: Optional[str] = None
    company_industry: Optional[str] = None
    company_description: Optional[str] = None
    company_location: Optional[str] = None
    job_title: Optional[str] = "Talent Acquisition Specialist"
    phone: Optional[str] = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    email: EmailStr
    reset_token: str
    new_password: str = Field(min_length=6, max_length=128)


class AccountSettingsUpdate(BaseModel):
    full_name: Optional[str] = None
    current_password: Optional[str] = None
    new_password: Optional[str] = Field(default=None, min_length=6, max_length=128)


class CompanyOut(BaseModel):
    id: int
    name: str
    website: Optional[str] = None
    industry: Optional[str] = None
    description: Optional[str] = None
    location: Optional[str] = None
    logo_url: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
    company: Optional[CompanyOut] = None


class CandidateProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    headline: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    preferred_role: Optional[str] = None
    preferred_location: Optional[str] = None
    skills: Optional[List[str]] = None
    education: Optional[List[Dict[str, Any]]] = None
    work_experience: Optional[List[Dict[str, Any]]] = None
    projects: Optional[List[Dict[str, Any]]] = None
    certifications: Optional[List[Dict[str, Any]]] = None
    total_experience_years: Optional[float] = None
    experience_level: Optional[str] = None
    summary: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None


class CandidateProfileOut(BaseModel):
    user_id: int
    full_name: str
    email: str
    headline: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    preferred_role: Optional[str] = None
    preferred_location: Optional[str] = None
    skills: List[str] = Field(default_factory=list)
    education: List[Dict[str, Any]] = Field(default_factory=list)
    work_experience: List[Dict[str, Any]] = Field(default_factory=list)
    projects: List[Dict[str, Any]] = Field(default_factory=list)
    certifications: List[Dict[str, Any]] = Field(default_factory=list)
    total_experience_years: float = 0.0
    experience_level: str = "FRESHER"
    summary: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    profile_completion: int = 0


class RecruiterProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    job_title: Optional[str] = None
    phone: Optional[str] = None
    department: Optional[str] = None
    company_name: Optional[str] = None
    company_website: Optional[str] = None
    company_industry: Optional[str] = None
    company_description: Optional[str] = None
    company_location: Optional[str] = None
    company_logo_url: Optional[str] = None


class ResumeParsedUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    skills: Optional[List[str]] = None
    education: Optional[List[Dict[str, Any]]] = None
    work_experience: Optional[List[Dict[str, Any]]] = None
    projects: Optional[List[Dict[str, Any]]] = None
    certifications: Optional[List[Dict[str, Any]]] = None
    total_experience_years: Optional[float] = None
    summary: Optional[str] = None
    sync_to_profile: bool = True


class ResumeOut(BaseModel):
    id: int
    user_id: int
    file_name: str
    file_size: int
    mime_type: Optional[str] = None
    is_primary: bool
    parsed_data: Dict[str, Any] = Field(default_factory=dict)
    processing_status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PortalJobCreate(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    description: str = Field(min_length=10)
    location: Optional[str] = None
    salary_range: Optional[str] = None
    employment_type: Optional[str] = None
    work_mode: Optional[str] = None
    experience_level: Optional[str] = None
    status: str = "ACTIVE"


class PortalJobUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    location: Optional[str] = None
    salary_range: Optional[str] = None
    employment_type: Optional[str] = None
    work_mode: Optional[str] = None
    experience_level: Optional[str] = None
    status: Optional[str] = None


class ApplicationCreate(BaseModel):
    job_id: int
    resume_id: int
    cover_letter: Optional[str] = None


class ApplicationStatusUpdate(BaseModel):
    status: ApplicationStatus
    recruiter_feedback: Optional[str] = None
    reapplication_allowed: Optional[bool] = None


class BulkShortlistRequest(BaseModel):
    application_ids: List[int]
    status: ApplicationStatus = ApplicationStatus.SHORTLISTED
    recruiter_feedback: Optional[str] = None


class RecruiterNoteCreate(BaseModel):
    note: str = Field(min_length=1)


class PortalInterviewCreate(BaseModel):
    application_id: int
    interview_type: InterviewType = InterviewType.TECHNICAL
    scheduled_at: Optional[datetime] = None
    custom_notes: Optional[str] = None
    send_immediately: bool = False


class InterviewRespondRequest(BaseModel):
    response: str  # ACCEPTED, DECLINED, RESCHEDULE_REQUESTED
    note: Optional[str] = None

