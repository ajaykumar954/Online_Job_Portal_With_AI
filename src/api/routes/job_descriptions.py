"""Job description API endpoints."""

from typing import List, Optional
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from loguru import logger

from src.database.database import get_db
from src.database.models import JobDescription as JobDescriptionModel
from src.models.schemas import (
    StructuredJobDescription, JobDescriptionUpload, 
    ErrorResponse, ProcessingStatus
)
from src.agents.job_description_agent import job_description_agent


router = APIRouter(prefix="/job-descriptions", tags=["Job Descriptions"])


@router.post("/", response_model=StructuredJobDescription)
async def create_job_description(
    job_data: JobDescriptionUpload,
    db: AsyncSession = Depends(get_db)
):
    """Create a new job description from text."""
    try:
        logger.info(f"Processing job description: {job_data.title}")
        
        # Analyze job description using AI agent
        structured_jd = await job_description_agent.analyze_job_description(job_data.description)
        
        # Save to database
        db_job = JobDescriptionModel(
            title=structured_jd.title,
            raw_description=job_data.description,
            structured_data=structured_jd.dict(),
            experience_level=structured_jd.requirements.experience_level,
            location=structured_jd.location,
            remote_work=structured_jd.remote_work,
            salary_range=structured_jd.salary_range
        )
        
        db.add(db_job)
        await db.commit()
        await db.refresh(db_job)
        
        logger.info(f"Job description created with ID: {db_job.id}")
        
        return structured_jd
        
    except Exception as e:
        logger.error(f"Error creating job description: {e}")
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to process job description: {str(e)}")


@router.post("/upload", response_model=StructuredJobDescription)
async def upload_job_description_file(
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db)
):
    """Upload and process a job description file."""
    try:
        # Validate file type
        if not file.content_type or "text" not in file.content_type:
            raise HTTPException(status_code=400, detail="Only text files are supported")
        
        # Read file content
        content = await file.read()
        description_text = content.decode('utf-8')
        
        if len(description_text.strip()) < 50:
            raise HTTPException(status_code=400, detail="Job description too short")
        
        # Use provided title or extract from content
        job_title = title or file.filename or "Uploaded Job Description"
        
        # Process using existing endpoint logic
        job_data = JobDescriptionUpload(title=job_title, description=description_text)
        return await create_job_description(job_data, db)
        
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="Invalid file encoding. Please use UTF-8.")
    except Exception as e:
        logger.error(f"Error uploading job description file: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to process file: {str(e)}")


@router.get("/", response_model=List[StructuredJobDescription])
async def list_job_descriptions(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db)
):
    """List all job descriptions."""
    try:
        result = await db.execute(
            select(JobDescriptionModel)
            .offset(skip)
            .limit(limit)
            .order_by(JobDescriptionModel.created_at.desc())
        )
        
        job_descriptions = result.scalars().all()
        
        # Convert to structured format
        structured_jds = []
        for jd in job_descriptions:
            try:
                structured_data = jd.structured_data
                if isinstance(structured_data, dict):
                    structured_jd = StructuredJobDescription(**structured_data)
                    structured_jds.append(structured_jd)
            except Exception as e:
                logger.warning(f"Error parsing job description {jd.id}: {e}")
                continue
        
        return structured_jds
        
    except Exception as e:
        logger.error(f"Error listing job descriptions: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve job descriptions")


@router.get("/{job_id}", response_model=StructuredJobDescription)
async def get_job_description(
    job_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get a specific job description by ID."""
    try:
        result = await db.execute(
            select(JobDescriptionModel).where(JobDescriptionModel.id == job_id)
        )
        
        job_description = result.scalar_one_or_none()
        
        if not job_description:
            raise HTTPException(status_code=404, detail="Job description not found")
        
        # Convert to structured format
        structured_data = job_description.structured_data
        if isinstance(structured_data, dict):
            return StructuredJobDescription(**structured_data)
        else:
            raise HTTPException(status_code=500, detail="Invalid job description data")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving job description {job_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve job description")


@router.put("/{job_id}", response_model=StructuredJobDescription)
async def update_job_description(
    job_id: int,
    job_data: JobDescriptionUpload,
    db: AsyncSession = Depends(get_db)
):
    """Update an existing job description."""
    try:
        # Get existing job description
        result = await db.execute(
            select(JobDescriptionModel).where(JobDescriptionModel.id == job_id)
        )
        
        db_job = result.scalar_one_or_none()
        
        if not db_job:
            raise HTTPException(status_code=404, detail="Job description not found")
        
        # Analyze updated job description
        structured_jd = await job_description_agent.analyze_job_description(job_data.description)
        
        # Update database record
        db_job.title = structured_jd.title
        db_job.raw_description = job_data.description
        db_job.structured_data = structured_jd.dict()
        db_job.experience_level = structured_jd.requirements.experience_level
        db_job.location = structured_jd.location
        db_job.remote_work = structured_jd.remote_work
        db_job.salary_range = structured_jd.salary_range
        
        await db.commit()
        await db.refresh(db_job)
        
        logger.info(f"Job description {job_id} updated successfully")
        
        return structured_jd
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating job description {job_id}: {e}")
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to update job description: {str(e)}")


@router.delete("/{job_id}")
async def delete_job_description(
    job_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Delete a job description."""
    try:
        # Get existing job description
        result = await db.execute(
            select(JobDescriptionModel).where(JobDescriptionModel.id == job_id)
        )
        
        db_job = result.scalar_one_or_none()
        
        if not db_job:
            raise HTTPException(status_code=404, detail="Job description not found")
        
        # Delete the job description
        await db.delete(db_job)
        await db.commit()
        
        logger.info(f"Job description {job_id} deleted successfully")
        
        return {"message": "Job description deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting job description {job_id}: {e}")
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to delete job description: {str(e)}")


@router.post("/batch", response_model=List[StructuredJobDescription])
async def batch_create_job_descriptions(
    job_descriptions: List[JobDescriptionUpload],
    db: AsyncSession = Depends(get_db)
):
    """Create multiple job descriptions in batch."""
    try:
        if len(job_descriptions) > 50:
            raise HTTPException(status_code=400, detail="Maximum 50 job descriptions per batch")
        
        logger.info(f"Processing batch of {len(job_descriptions)} job descriptions")
        
        # Process all job descriptions
        raw_texts = [jd.description for jd in job_descriptions]
        structured_jds = await job_description_agent.batch_analyze_job_descriptions(raw_texts)
        
        # Save to database
        db_jobs = []
        for i, structured_jd in enumerate(structured_jds):
            db_job = JobDescriptionModel(
                title=structured_jd.title,
                raw_description=job_descriptions[i].description,
                structured_data=structured_jd.dict(),
                experience_level=structured_jd.requirements.experience_level,
                location=structured_jd.location,
                remote_work=structured_jd.remote_work,
                salary_range=structured_jd.salary_range
            )
            db_jobs.append(db_job)
        
        db.add_all(db_jobs)
        await db.commit()
        
        logger.info(f"Batch created {len(db_jobs)} job descriptions")
        
        return structured_jds
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in batch job description creation: {e}")
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to process batch: {str(e)}")