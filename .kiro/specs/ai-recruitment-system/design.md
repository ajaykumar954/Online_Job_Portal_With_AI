# AI Recruitment System Design Document

## Overview

The AI Recruitment System is a sophisticated multi-agentic platform that automates the entire recruitment pipeline using state-of-the-art AI models and distributed processing. The system processes job descriptions and CVs, performs intelligent matching, and manages candidate communication through specialized AI agents working in coordination.

### Key Design Principles
- **Multi-Agent Architecture**: Specialized agents for different tasks with clear responsibilities
- **Scalability**: Designed to handle hundreds of CVs and multiple job descriptions efficiently
- **Modularity**: Loosely coupled components for easy maintenance and updates
- **AI-First Approach**: Leveraging latest language models and ML techniques
- **Industry Standards**: Following enterprise-grade security and performance practices

## Architecture

### High-Level System Architecture

```mermaid
graph TB
    subgraph "Input Layer"
        JD[Job Descriptions CSV]
        CVs[CV PDFs]
        Config[Configuration]
    end
    
    subgraph "Agent Orchestrator"
        Orchestrator[Main Orchestrator]
    end
    
    subgraph "AI Agents"
        JDA[Job Description Agent]
        CVA[CV Processing Agent]
        MA[Matching Agent]
        SA[Shortlisting Agent]
        ISA[Interview Scheduling Agent]
    end
    
    subgraph "AI Models & Services"
        LLM[Llama 3.1 8B / Mistral 7B]
        Embeddings[MiniLM-L6-v2 / MPNet]
        NER[spaCy en_core_web_sm]
        Similarity[FAISS + Cosine Similarity]
    end
    
    subgraph "Data Layer"
        SQLite[(SQLite Database)]
        FileStore[File Storage]
        Cache[Redis Cache]
    end
    
    subgraph "Output Layer"
        Dashboard[Web Dashboard]
        Reports[Reports & Analytics]
        Emails[Email Service]
    end
    
    JD --> Orchestrator
    CVs --> Orchestrator
    Config --> Orchestrator
    
    Orchestrator --> JDA
    Orchestrator --> CVA
    Orchestrator --> MA
    Orchestrator --> SA
    Orchestrator --> ISA
    
    JDA --> LLM
    CVA --> LLM
    MA --> Embeddings
    MA --> Similarity
    CVA --> NER
    
    JDA --> SQLite
    CVA --> SQLite
    MA --> SQLite
    SA --> SQLite
    ISA --> SQLite
    
    SQLite --> Dashboard
    SQLite --> Reports
    ISA --> Emails
    
    FileStore --> CVA
    Cache --> MA
```

### Technology Stack

**Core Framework:**
- Python 3.11+ with asyncio for concurrent processing
- FastAPI for web interface and API endpoints
- SQLAlchemy for database ORM
- Pydantic for data validation

**AI/ML Stack:**
- Hugging Face Transformers with latest open-source models:
  - Llama 3.1 8B Instruct for text processing and analysis
  - Mistral 7B Instruct v0.3 as fallback LLM
  - all-MiniLM-L6-v2 for fast embeddings
  - all-mpnet-base-v2 for high-quality embeddings
- spaCy with en_core_web_sm for NLP and named entity recognition
- scikit-learn for similarity calculations and ML utilities
- FAISS for efficient similarity search and vector operations
- Transformers pipeline for easy model loading and inference

**Data Processing:**
- PyPDF2/pdfplumber for PDF extraction
- pandas for data manipulation
- numpy for numerical operations
- asyncio for concurrent processing

**Infrastructure:**
- SQLite for primary database
- Redis for caching (optional)
- Docker for containerization
- Nginx for reverse proxy (production)

## Components and Interfaces

### 1. Agent Orchestrator

**Purpose**: Central coordinator that manages the workflow between different AI agents.

**Key Responsibilities:**
- Initialize and coordinate all AI agents
- Manage data flow between agents
- Handle error recovery and retry logic
- Monitor system performance and resource usage

**Interface:**
```python
class AgentOrchestrator:
    async def process_recruitment_batch(
        self, 
        job_descriptions: List[JobDescription],
        cv_files: List[Path]
    ) -> RecruitmentResults
    
    async def get_processing_status(self, batch_id: str) -> ProcessingStatus
    async def cancel_processing(self, batch_id: str) -> bool
```

### 2. Job Description Agent

**Purpose**: Analyzes and structures job descriptions using advanced NLP.

**Key Features:**
- Multi-model approach using GPT-4 for understanding and spaCy for entity extraction
- Structured output with categorized requirements
- Skill taxonomy mapping for consistent categorization
- Experience level inference from job descriptions

**Interface:**
```python
class JobDescriptionAgent:
    async def analyze_job_description(self, jd_text: str) -> StructuredJobDescription
    async def extract_requirements(self, jd_text: str) -> JobRequirements
    async def categorize_skills(self, skills: List[str]) -> CategorizedSkills
```

**Output Schema:**
```python
class StructuredJobDescription(BaseModel):
    title: str
    summary: str
    required_skills: CategorizedSkills
    preferred_skills: CategorizedSkills
    experience_level: ExperienceLevel
    education_requirements: List[str]
    responsibilities: List[str]
    company_info: Optional[str]
    salary_range: Optional[str]
    location: Optional[str]
```

### 3. CV Processing Agent

**Purpose**: Extracts and structures candidate information from PDF CVs.

**Key Features:**
- Multi-stage PDF processing with fallback methods
- Advanced text extraction handling various CV formats
- Named entity recognition for contact information
- Skills extraction using domain-specific models
- Experience timeline construction

**Interface:**
```python
class CVProcessingAgent:
    async def process_cv(self, cv_path: Path) -> CandidateProfile
    async def extract_contact_info(self, cv_text: str) -> ContactInfo
    async def extract_experience(self, cv_text: str) -> List[WorkExperience]
    async def extract_skills(self, cv_text: str) -> CategorizedSkills
```

**Output Schema:**
```python
class CandidateProfile(BaseModel):
    name: str
    contact_info: ContactInfo
    summary: Optional[str]
    skills: CategorizedSkills
    work_experience: List[WorkExperience]
    education: List[Education]
    certifications: List[Certification]
    total_experience_years: float
    cv_file_path: str
```

### 4. Matching Agent

**Purpose**: Calculates sophisticated match scores between candidates and job requirements.

**Key Features:**
- Semantic similarity using sentence transformers
- Multi-dimensional scoring (skills, experience, education)
- Weighted scoring with configurable parameters
- Explanation generation for match decisions
- Batch processing optimization

**Scoring Algorithm:**
```python
def calculate_match_score(candidate: CandidateProfile, job: StructuredJobDescription) -> MatchResult:
    # Skills matching (40% weight)
    skills_score = calculate_skills_similarity(candidate.skills, job.required_skills)
    
    # Experience matching (30% weight)
    experience_score = calculate_experience_match(candidate.work_experience, job.experience_level)
    
    # Education matching (20% weight)
    education_score = calculate_education_match(candidate.education, job.education_requirements)
    
    # Additional factors (10% weight)
    additional_score = calculate_additional_factors(candidate, job)
    
    total_score = (skills_score * 0.4 + experience_score * 0.3 + 
                  education_score * 0.2 + additional_score * 0.1)
    
    return MatchResult(
        total_score=total_score,
        breakdown=ScoreBreakdown(...),
        explanation=generate_explanation(...)
    )
```

### 5. Shortlisting Agent

**Purpose**: Applies business logic to select candidates for interviews.

**Key Features:**
- Configurable threshold-based filtering
- Diversity considerations in shortlisting
- Ranking algorithms with multiple criteria
- Automatic shortlist optimization

**Interface:**
```python
class ShortlistingAgent:
    async def generate_shortlist(
        self, 
        matches: List[MatchResult], 
        criteria: ShortlistingCriteria
    ) -> Shortlist
    
    async def optimize_shortlist(self, shortlist: Shortlist) -> OptimizedShortlist
```

### 6. Interview Scheduling Agent

**Purpose**: Generates personalized interview invitations and manages scheduling.

**Key Features:**
- Template-based email generation with personalization
- Calendar integration for scheduling
- Multi-format interview support (in-person, video, phone)
- Follow-up automation

**Interface:**
```python
class InterviewSchedulingAgent:
    async def generate_interview_invitation(
        self, 
        candidate: CandidateProfile, 
        job: StructuredJobDescription
    ) -> InterviewInvitation
    
    async def send_invitations(self, invitations: List[InterviewInvitation]) -> SendResults
```

## Data Models

### Database Schema

```sql
-- Job Descriptions
CREATE TABLE job_descriptions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title VARCHAR(255) NOT NULL,
    raw_description TEXT NOT NULL,
    structured_data JSON NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Candidates
CREATE TABLE candidates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255),
    phone VARCHAR(50),
    cv_file_path VARCHAR(500) NOT NULL,
    structured_data JSON NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Match Results
CREATE TABLE match_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_description_id INTEGER NOT NULL,
    candidate_id INTEGER NOT NULL,
    match_score DECIMAL(5,2) NOT NULL,
    score_breakdown JSON NOT NULL,
    explanation TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (job_description_id) REFERENCES job_descriptions(id),
    FOREIGN KEY (candidate_id) REFERENCES candidates(id)
);

-- Shortlists
CREATE TABLE shortlists (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_description_id INTEGER NOT NULL,
    candidate_id INTEGER NOT NULL,
    rank INTEGER NOT NULL,
    status VARCHAR(50) DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (job_description_id) REFERENCES job_descriptions(id),
    FOREIGN KEY (candidate_id) REFERENCES candidates(id)
);

-- Interview Invitations
CREATE TABLE interview_invitations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    shortlist_id INTEGER NOT NULL,
    email_content TEXT NOT NULL,
    sent_at TIMESTAMP,
    status VARCHAR(50) DEFAULT 'draft',
    response_received BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (shortlist_id) REFERENCES shortlists(id)
);

-- Processing Batches
CREATE TABLE processing_batches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_name VARCHAR(255),
    status VARCHAR(50) DEFAULT 'processing',
    total_cvs INTEGER,
    processed_cvs INTEGER DEFAULT 0,
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP
);
```

### Core Data Models

```python
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from enum import Enum
from datetime import datetime

class ExperienceLevel(str, Enum):
    ENTRY = "entry"
    JUNIOR = "junior"
    MID = "mid"
    SENIOR = "senior"
    LEAD = "lead"
    EXECUTIVE = "executive"

class SkillCategory(str, Enum):
    TECHNICAL = "technical"
    SOFT = "soft"
    DOMAIN = "domain"
    TOOLS = "tools"
    LANGUAGES = "languages"

class CategorizedSkills(BaseModel):
    technical: List[str] = []
    soft: List[str] = []
    domain: List[str] = []
    tools: List[str] = []
    languages: List[str] = []

class WorkExperience(BaseModel):
    job_title: str
    company: str
    duration_months: int
    start_date: Optional[str]
    end_date: Optional[str]
    responsibilities: List[str] = []
    technologies_used: List[str] = []

class Education(BaseModel):
    degree: str
    institution: str
    field_of_study: Optional[str]
    graduation_year: Optional[int]
    gpa: Optional[float]

class ContactInfo(BaseModel):
    email: Optional[str]
    phone: Optional[str]
    linkedin: Optional[str]
    github: Optional[str]
    location: Optional[str]

class MatchResult(BaseModel):
    candidate_id: int
    job_description_id: int
    total_score: float = Field(..., ge=0, le=100)
    skills_score: float
    experience_score: float
    education_score: float
    additional_score: float
    explanation: str
    recommendations: List[str] = []
    created_at: datetime = Field(default_factory=datetime.now)
```

## Error Handling

### Error Categories and Strategies

**1. PDF Processing Errors**
- Corrupted or unreadable PDFs
- Password-protected files
- Unusual formatting

*Strategy*: Multi-stage fallback processing with different PDF libraries, manual review flagging

**2. AI Model Errors**
- API rate limits
- Model unavailability
- Parsing failures

*Strategy*: Exponential backoff, model fallbacks, graceful degradation

**3. Data Validation Errors**
- Incomplete candidate information
- Invalid job descriptions
- Schema mismatches

*Strategy*: Comprehensive validation with detailed error messages, partial processing capabilities

**4. System Resource Errors**
- Memory limitations
- Disk space issues
- Database connection failures

*Strategy*: Resource monitoring, batch size adjustment, connection pooling

### Error Recovery Mechanisms

```python
class ErrorHandler:
    async def handle_pdf_processing_error(self, error: PDFProcessingError) -> ProcessingResult:
        if isinstance(error, CorruptedPDFError):
            return await self.try_alternative_pdf_parser(error.file_path)
        elif isinstance(error, PasswordProtectedError):
            return ProcessingResult(status="manual_review_required", error=str(error))
        else:
            return ProcessingResult(status="failed", error=str(error))
    
    async def handle_ai_model_error(self, error: AIModelError) -> ModelResult:
        if isinstance(error, RateLimitError):
            await asyncio.sleep(error.retry_after)
            return await self.retry_with_backoff()
        elif isinstance(error, ModelUnavailableError):
            return await self.fallback_to_alternative_model()
        else:
            return ModelResult(status="failed", error=str(error))
```

## Testing Strategy

### Unit Testing
- Individual agent functionality testing
- Data model validation testing
- Utility function testing
- Mock AI model responses for consistent testing

### Integration Testing
- End-to-end workflow testing
- Database integration testing
- AI model integration testing
- Error handling pathway testing

### Performance Testing
- Load testing with 200+ CVs
- Memory usage profiling
- Database query optimization testing
- Concurrent processing testing

### Test Data Strategy
```python
# Test fixtures for consistent testing
@pytest.fixture
def sample_job_description():
    return JobDescription(
        title="Senior Software Engineer",
        description="Looking for experienced Python developer...",
        requirements=["Python", "Django", "5+ years experience"]
    )

@pytest.fixture
def sample_cv_data():
    return CandidateProfile(
        name="John Doe",
        skills=CategorizedSkills(
            technical=["Python", "Django", "PostgreSQL"],
            soft=["Leadership", "Communication"]
        ),
        work_experience=[
            WorkExperience(
                job_title="Software Engineer",
                company="Tech Corp",
                duration_months=36
            )
        ]
    )
```

### Quality Assurance Metrics
- Match accuracy validation against human reviewers
- Processing time benchmarks
- Error rate monitoring
- User satisfaction scoring

## Performance Optimization

### Concurrent Processing
```python
async def process_cvs_concurrently(cv_files: List[Path], max_concurrent: int = 10):
    semaphore = asyncio.Semaphore(max_concurrent)
    
    async def process_single_cv(cv_path: Path):
        async with semaphore:
            return await cv_processing_agent.process_cv(cv_path)
    
    tasks = [process_single_cv(cv_path) for cv_path in cv_files]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    return results
```

### Caching Strategy
- Embedding caching for frequently used skills
- Job description analysis caching
- Database query result caching
- File processing result caching

### Database Optimization
- Proper indexing on frequently queried columns
- Connection pooling for concurrent access
- Query optimization for large datasets
- Batch insert operations for bulk data

### Memory Management
- Streaming PDF processing for large files
- Garbage collection optimization
- Memory-mapped file access for large datasets
- Progressive result processing

## Security Considerations

### Data Privacy
- PII encryption in database
- Secure file storage with access controls
- Data retention policies
- GDPR compliance measures

### System Security
- Input validation and sanitization
- SQL injection prevention
- API rate limiting
- Secure configuration management

### Access Control
- Role-based access control
- API authentication
- Audit logging
- Session management

## Deployment Architecture

### Development Environment
```yaml
# docker-compose.yml
version: '3.8'
services:
  app:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=sqlite:///./recruitment.db
      - OPENAI_API_KEY=${OPENAI_API_KEY}
    volumes:
      - ./data:/app/data
      - ./logs:/app/logs
  
  redis:
    image: redis:alpine
    ports:
      - "6379:6379"
```

### Production Considerations
- Load balancing for multiple instances
- Database replication and backup
- Monitoring and alerting
- Log aggregation and analysis
- Automated deployment pipelines

This design provides a robust, scalable foundation for building an industry-grade AI recruitment system that can handle the complexity and scale requirements of modern hiring processes.