from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from loguru import logger

from src.database.database import get_db
from src.database.models import JobDescription, Candidate, MatchResult, Shortlist, InterviewInvitation
from src.models.schemas import (
    JobDescriptionCreate,
    JobDescriptionUpdate,
    JobDescriptionResponse,
    StructuredJobDescription,
    CandidateProfile,
)
from src.agents.orchestrator import orchestrator
from src.utils.file_utils import save_uploaded_file, extract_text_from_file

router = APIRouter(prefix="/job-descriptions", tags=["Job Descriptions"])


@router.post("/", response_model=JobDescriptionResponse, status_code=status.HTTP_201_CREATED)
async def create_job_description(
    payload: JobDescriptionCreate,
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new job description, automatically parse and structure requirements with NLP,
    and persist to database. Always returns with real integer ID.
    """
    if not payload.title.strip() or not payload.description.strip():
        raise HTTPException(status_code=400, detail="Job title and description cannot be empty.")

    try:
        # Structure requirements using AI/NLP
        structured: StructuredJobDescription = orchestrator.process_job(
            title=payload.title,
            description=payload.description,
        )

        job = JobDescription(
            title=payload.title.strip(),
            description=payload.description.strip(),
            structured_data=structured.model_dump(),
            location=structured.requirements.location or "Remote / Flexible",
            salary_range=structured.requirements.salary_range,
            employment_type=structured.requirements.employment_type or "Full-time",
            work_mode=structured.requirements.remote_work or "On-site",
            experience_level=structured.requirements.experience_level.value,
            status="ACTIVE",
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )

        db.add(job)
        await db.commit()
        await db.refresh(job)

        logger.info(f"Created Job Description #{job.id}: '{job.title}'")
        return job
    except Exception as e:
        logger.error(f"Error creating job description: {e}")
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to process job description: {str(e)}")


@router.get("/", response_model=List[JobDescriptionResponse])
async def list_job_descriptions(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
):
    """Retrieve all job descriptions ordered by newest first."""
    stmt = select(JobDescription).order_by(JobDescription.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(stmt)
    jobs = result.scalars().all()
    return jobs


@router.get("/{job_id}", response_model=JobDescriptionResponse)
async def get_job_description(
    job_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get single job description by ID."""
    if job_id <= 0:
        raise HTTPException(status_code=400, detail="Invalid job ID.")

    stmt = select(JobDescription).where(JobDescription.id == job_id)
    result = await db.execute(stmt)
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail=f"Job description #{job_id} not found.")
    return job


@router.put("/{job_id}", response_model=JobDescriptionResponse)
async def update_job_description(
    job_id: int,
    payload: JobDescriptionUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update job title and/or description, re-parsing NLP requirements."""
    if job_id <= 0:
        raise HTTPException(status_code=400, detail="Invalid job ID.")

    stmt = select(JobDescription).where(JobDescription.id == job_id)
    result = await db.execute(stmt)
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail=f"Job description #{job_id} not found.")

    if payload.title is not None:
        job.title = payload.title.strip()
    if payload.description is not None:
        job.description = payload.description.strip()

    # Re-parse structured data with updated content
    structured = orchestrator.process_job(title=job.title, description=job.description)
    job.structured_data = structured.model_dump()
    job.updated_at = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(job)
    logger.info(f"Updated Job Description #{job.id}: '{job.title}'")
    return job


@router.delete("/{job_id}", status_code=status.HTTP_200_OK)
async def delete_job_description(
    job_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Delete a job description and all associated matches and shortlists."""
    if job_id <= 0:
        raise HTTPException(status_code=400, detail="Invalid job ID.")

    stmt = select(JobDescription).where(JobDescription.id == job_id)
    result = await db.execute(stmt)
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail=f"Job description #{job_id} not found.")

    await db.delete(job)
    await db.commit()
    logger.info(f"Deleted Job Description #{job_id}")
    return {"message": f"Job description #{job_id} deleted successfully.", "id": job_id}


@router.post("/upload", response_model=JobDescriptionResponse, status_code=status.HTTP_201_CREATED)
async def upload_job_description_file(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """Upload a TXT, PDF, or DOCX file containing a job description, parse it, and save it."""
    try:
        orig_name, file_path, _ = await save_uploaded_file(file)
        text_content = extract_text_from_file(file_path)

        lines = [line.strip() for line in text_content.split("\n") if line.strip()]
        title = lines[0] if lines else orig_name

        structured = orchestrator.process_job(title=title, description=text_content)

        job = JobDescription(
            title=title[:255],
            description=text_content,
            structured_data=structured.model_dump(),
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        db.add(job)
        await db.commit()
        await db.refresh(job)
        return job
    except Exception as e:
        logger.error(f"Failed to upload job description file: {e}")
        await db.rollback()
        raise HTTPException(status_code=400, detail=f"Failed to process job file: {str(e)}")


@router.post("/batch", response_model=List[JobDescriptionResponse], status_code=status.HTTP_201_CREATED)
async def batch_create_jobs(
    jobs: List[JobDescriptionCreate],
    db: AsyncSession = Depends(get_db),
):
    """Batch create multiple job descriptions."""
    if not jobs:
        raise HTTPException(status_code=400, detail="Batch list cannot be empty.")

    created = []
    for item in jobs:
        structured = orchestrator.process_job(title=item.title, description=item.description)
        job = JobDescription(
            title=item.title.strip(),
            description=item.description.strip(),
            structured_data=structured.model_dump(),
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        db.add(job)
        created.append(job)

    await db.commit()
    for job in created:
        await db.refresh(job)
    return created


@router.post("/seed-demo", status_code=status.HTTP_201_CREATED)
async def seed_demo_data(db: AsyncSession = Depends(get_db)):
    """
    Seed standard demo data as specified in requirement 40:
    Job: Python Backend Developer
    Candidate: Ajay Kumar
    """
    # 1. Check if demo job already exists
    stmt = select(JobDescription).where(JobDescription.title == "Python Backend Developer")
    existing_job = (await db.execute(stmt)).scalar_one_or_none()

    if not existing_job:
        job_desc_text = """We are looking for a Python Backend Developer.
Requirements:
2+ years Python
FastAPI or Django
REST APIs
SQL
PostgreSQL
Git
Docker

Responsibilities:
Build backend applications
Develop REST APIs
Work with databases
Write clean code
Fix bugs
Collaborate with frontend developers

Education:
Bachelor's degree in Computer Science."""

        structured_job = orchestrator.process_job("Python Backend Developer", job_desc_text)
        demo_job = JobDescription(
            title="Python Backend Developer",
            description=job_desc_text,
            structured_data=structured_job.model_dump(),
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        db.add(demo_job)
        await db.commit()
        await db.refresh(demo_job)
    else:
        demo_job = existing_job

    # 2. Check if demo candidate already exists
    stmt_cand = select(Candidate).where(Candidate.email == "ajay@example.com")
    existing_cand = (await db.execute(stmt_cand)).scalar_one_or_none()

    if not existing_cand:
        demo_cv_text = """Ajay Kumar
Email: ajay@example.com
Phone: +1 555-0199
Location: San Francisco, CA

Professional Summary:
Passionate Software Engineer with 3 years of hands-on experience building scalable backend services and REST APIs with Python and FastAPI.

Technical Skills:
Python, FastAPI, SQL, PostgreSQL, Git, Docker, Machine Learning, Redis, Linux, Unit Testing

Work Experience:
Software Engineer | TechCore Solutions | 2023 - Present
- Built high-throughput REST APIs using FastAPI and PostgreSQL.
- Containerized microservices using Docker and maintained CI/CD pipelines with Git.
- Optimized SQL database queries reducing latency by 35%.

Junior Developer | DataWave Systems | 2021 - 2023
- Developed Python data integration scripts and automated report generation.
- Implemented unit tests and collaborated with frontend teams.

Education:
B.Tech Computer Science | State University | 2017 - 2021

Certifications:
Certified Docker Associate (2022)"""

        # Parse profile
        from src.utils.text_utils import segment_sections
        parsed_profile = orchestrator.cv_agent.parse_cv.__wrapped__(orchestrator.cv_agent, "demo_cv.txt", "demo_cv.txt") if hasattr(orchestrator.cv_agent.parse_cv, "__wrapped__") else None

        # Build candidate profile directly with exact values
        demo_cand = Candidate(
            name="Ajay Kumar",
            email="ajay@example.com",
            phone="+1 555-0199",
            file_name="ajay_kumar_cv.txt",
            file_path="./data/cvs/ajay_kumar_cv.txt",
            structured_data={
                "name": "Ajay Kumar",
                "contact_info": {
                    "name": "Ajay Kumar",
                    "email": "ajay@example.com",
                    "phone": "+1 555-0199",
                    "location": "San Francisco, CA"
                },
                "skills": ["Python", "FastAPI", "SQL", "PostgreSQL", "Git", "Docker", "Machine Learning", "Redis", "Linux", "Unit Testing"],
                "total_experience_years": 3.0,
                "experience_level": "MID",
                "education": [{"degree": "B.Tech", "institution": "State University", "year": "2021"}],
                "certifications": [{"name": "Certified Docker Associate", "year": "2022"}],
                "summary": "Passionate Software Engineer with 3 years of experience building scalable backend services.",
                "work_experience": [
                    {"title": "Software Engineer", "company": "TechCore Solutions", "duration": "2023 - Present", "years": 1.5, "description": "Built high-throughput REST APIs with FastAPI."},
                    {"title": "Junior Developer", "company": "DataWave Systems", "duration": "2021 - 2023", "years": 1.5, "description": "Developed Python scripts and unit tests."}
                ]
            },
            processing_status="COMPLETED",
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        db.add(demo_cand)
        await db.commit()
        await db.refresh(demo_cand)
    else:
        demo_cand = existing_cand

    return {
        "message": "Demo data seeded successfully.",
        "job": {"id": demo_job.id, "title": demo_job.title},
        "candidate": {"id": demo_cand.id, "name": demo_cand.name, "email": demo_cand.email}
    }
