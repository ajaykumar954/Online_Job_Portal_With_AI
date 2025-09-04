"""Candidate API endpoints."""

import os
import shutil
import asyncio
from typing import List, Optional
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from loguru import logger

from src.database.database import get_db
from src.database.models import Candidate as CandidateModel
from src.models.schemas import (
    CandidateProfile, CVUploadResponse, ErrorResponse, ProcessingStatus
)
from src.agents.cv_processing_agent import cv_processing_agent
from config import settings


router = APIRouter(prefix="/candidates", tags=["Candidates"])


@router.post("/upload-cv", response_model=CVUploadResponse)
async def upload_cv(
    file: UploadFile = File(...),
    process_immediately: bool = Form(True),
    db: AsyncSession = Depends(get_db)
):
    """Upload a CV file."""
    try:
        # Validate file type
        if not file.filename or not file.filename.lower().endswith('.pdf'):
            raise HTTPException(status_code=400, detail="Only PDF files are supported")
        
        # Create unique filename
        timestamp = str(int(asyncio.get_event_loop().time()))
        safe_filename = f"{timestamp}_{file.filename}"
        file_path = settings.cv_dir / safe_filename
        
        # Save file
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        file_size = file_path.stat().st_size
        
        logger.info(f"CV uploaded: {safe_filename} ({file_size} bytes)")
        
        # Process immediately if requested
        if process_immediately:
            try:
                result = await cv_processing_agent.process_cv(file_path)
                
                if result.success and result.candidate_profile:
                    # Save to database
                    db_candidate = CandidateModel(
                        name=result.candidate_profile.name,
                        email=result.candidate_profile.contact_info.email,
                        phone=result.candidate_profile.contact_info.phone,
                        cv_file_path=str(file_path),
                        structured_data=result.candidate_profile.dict(),
                        total_experience_years=result.candidate_profile.total_experience_years,
                        location=result.candidate_profile.contact_info.location,
                        current_job_title=result.candidate_profile.work_experience[0].job_title if result.candidate_profile.work_experience else None,
                        processing_status=ProcessingStatus.COMPLETED
                    )
                    
                    db.add(db_candidate)
                    await db.commit()
                    await db.refresh(db_candidate)
                    
                    logger.info(f"Candidate processed and saved: {result.candidate_profile.name}")
                else:
                    logger.warning(f"CV processing failed: {result.error_message}")
                    
            except Exception as e:
                logger.error(f"Error processing CV: {e}")
                # Continue with upload response even if processing fails
        
        return CVUploadResponse(
            filename=safe_filename,
            file_path=str(file_path),
            file_size=file_size
        )
        
    except Exception as e:
        logger.error(f"Error uploading CV: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to upload CV: {str(e)}")


@router.post("/batch-upload", response_model=List[CVUploadResponse])
async def batch_upload_cvs(
    files: List[UploadFile] = File(...),
    process_immediately: bool = Form(False),
    db: AsyncSession = Depends(get_db)
):
    """Upload multiple CV files."""
    try:
        if len(files) > 100:
            raise HTTPException(status_code=400, detail="Maximum 100 files per batch")
        
        logger.info(f"Batch uploading {len(files)} CV files")
        
        upload_results = []
        
        for file in files:
            try:
                # Validate file
                if not file.filename or not file.filename.lower().endswith('.pdf'):
                    logger.warning(f"Skipping non-PDF file: {file.filename}")
                    continue
                
                # Create unique filename
                timestamp = str(int(asyncio.get_event_loop().time() * 1000000))  # Microseconds for uniqueness
                safe_filename = f"{timestamp}_{file.filename}"
                file_path = settings.cv_dir / safe_filename
                
                # Save file
                with open(file_path, "wb") as buffer:
                    shutil.copyfileobj(file.file, buffer)
                
                file_size = file_path.stat().st_size
                
                upload_results.append(CVUploadResponse(
                    filename=safe_filename,
                    file_path=str(file_path),
                    file_size=file_size
                ))
                
            except Exception as e:
                logger.error(f"Error uploading file {file.filename}: {e}")
                continue
        
        # Process immediately if requested
        if process_immediately and upload_results:
            try:
                file_paths = [result.file_path for result in upload_results]
                processing_results = await cv_processing_agent.batch_process_cvs(file_paths)
                
                # Save successful results to database
                for i, result in enumerate(processing_results):
                    if result.success and result.candidate_profile:
                        try:
                            db_candidate = CandidateModel(
                                name=result.candidate_profile.name,
                                email=result.candidate_profile.contact_info.email,
                                phone=result.candidate_profile.contact_info.phone,
                                cv_file_path=file_paths[i],
                                structured_data=result.candidate_profile.dict(),
                                total_experience_years=result.candidate_profile.total_experience_years,
                                location=result.candidate_profile.contact_info.location,
                                current_job_title=result.candidate_profile.work_experience[0].job_title if result.candidate_profile.work_experience else None,
                                processing_status=ProcessingStatus.COMPLETED
                            )
                            
                            db.add(db_candidate)
                            
                        except Exception as e:
                            logger.error(f"Error saving candidate {i}: {e}")
                            continue
                
                await db.commit()
                logger.info(f"Batch processing completed for {len(upload_results)} files")
                
            except Exception as e:
                logger.error(f"Error in batch processing: {e}")
        
        return upload_results
        
    except Exception as e:
        logger.error(f"Error in batch upload: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to upload files: {str(e)}")


@router.post("/process/{candidate_id}")
async def process_candidate_cv(
    candidate_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Process a candidate's CV that was uploaded but not processed."""
    try:
        # Get candidate
        result = await db.execute(
            select(CandidateModel).where(CandidateModel.id == candidate_id)
        )
        
        candidate = result.scalar_one_or_none()
        
        if not candidate:
            raise HTTPException(status_code=404, detail="Candidate not found")
        
        if candidate.processing_status == ProcessingStatus.COMPLETED:
            raise HTTPException(status_code=400, detail="Candidate already processed")
        
        # Update status to processing
        candidate.processing_status = ProcessingStatus.PROCESSING
        await db.commit()
        
        try:
            # Process CV
            processing_result = await cv_processing_agent.process_cv(candidate.cv_file_path)
            
            if processing_result.success and processing_result.candidate_profile:
                # Update candidate with processed data
                candidate.name = processing_result.candidate_profile.name
                candidate.email = processing_result.candidate_profile.contact_info.email
                candidate.phone = processing_result.candidate_profile.contact_info.phone
                candidate.structured_data = processing_result.candidate_profile.dict()
                candidate.total_experience_years = processing_result.candidate_profile.total_experience_years
                candidate.location = processing_result.candidate_profile.contact_info.location
                candidate.current_job_title = processing_result.candidate_profile.work_experience[0].job_title if processing_result.candidate_profile.work_experience else None
                candidate.processing_status = ProcessingStatus.COMPLETED
                candidate.processing_error = None
                
                await db.commit()
                
                logger.info(f"Candidate {candidate_id} processed successfully")
                
                return {"message": "Candidate processed successfully", "candidate_name": processing_result.candidate_profile.name}
            else:
                # Update with error
                candidate.processing_status = ProcessingStatus.FAILED
                candidate.processing_error = processing_result.error_message
                await db.commit()
                
                raise HTTPException(status_code=500, detail=f"Processing failed: {processing_result.error_message}")
                
        except Exception as e:
            # Update with error
            candidate.processing_status = ProcessingStatus.FAILED
            candidate.processing_error = str(e)
            await db.commit()
            raise
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing candidate {candidate_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to process candidate: {str(e)}")


@router.get("/", response_model=List[CandidateProfile])
async def list_candidates(
    skip: int = 0,
    limit: int = 100,
    status: Optional[ProcessingStatus] = None,
    db: AsyncSession = Depends(get_db)
):
    """List all candidates."""
    try:
        query = select(CandidateModel).offset(skip).limit(limit).order_by(CandidateModel.created_at.desc())
        
        if status:
            query = query.where(CandidateModel.processing_status == status)
        
        result = await db.execute(query)
        candidates = result.scalars().all()
        
        # Convert to candidate profiles
        candidate_profiles = []
        for candidate in candidates:
            try:
                if candidate.structured_data and isinstance(candidate.structured_data, dict):
                    profile = CandidateProfile(**candidate.structured_data)
                    candidate_profiles.append(profile)
            except Exception as e:
                logger.warning(f"Error parsing candidate {candidate.id}: {e}")
                continue
        
        return candidate_profiles
        
    except Exception as e:
        logger.error(f"Error listing candidates: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve candidates")


@router.get("/{candidate_id}", response_model=CandidateProfile)
async def get_candidate(
    candidate_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get a specific candidate by ID."""
    try:
        result = await db.execute(
            select(CandidateModel).where(CandidateModel.id == candidate_id)
        )
        
        candidate = result.scalar_one_or_none()
        
        if not candidate:
            raise HTTPException(status_code=404, detail="Candidate not found")
        
        # Convert to candidate profile
        if candidate.structured_data and isinstance(candidate.structured_data, dict):
            return CandidateProfile(**candidate.structured_data)
        else:
            raise HTTPException(status_code=500, detail="Invalid candidate data")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving candidate {candidate_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve candidate")


@router.delete("/{candidate_id}")
async def delete_candidate(
    candidate_id: int,
    delete_file: bool = False,
    db: AsyncSession = Depends(get_db)
):
    """Delete a candidate."""
    try:
        # Get candidate
        result = await db.execute(
            select(CandidateModel).where(CandidateModel.id == candidate_id)
        )
        
        candidate = result.scalar_one_or_none()
        
        if not candidate:
            raise HTTPException(status_code=404, detail="Candidate not found")
        
        # Delete file if requested
        if delete_file and candidate.cv_file_path:
            try:
                file_path = Path(candidate.cv_file_path)
                if file_path.exists():
                    file_path.unlink()
                    logger.info(f"Deleted CV file: {candidate.cv_file_path}")
            except Exception as e:
                logger.warning(f"Error deleting CV file: {e}")
        
        # Delete candidate from database
        await db.delete(candidate)
        await db.commit()
        
        logger.info(f"Candidate {candidate_id} deleted successfully")
        
        return {"message": "Candidate deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting candidate {candidate_id}: {e}")
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to delete candidate: {str(e)}")


@router.get("/{candidate_id}/cv-file")
async def download_cv_file(
    candidate_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Download the original CV file for a candidate."""
    try:
        # Get candidate
        result = await db.execute(
            select(CandidateModel).where(CandidateModel.id == candidate_id)
        )
        
        candidate = result.scalar_one_or_none()
        
        if not candidate:
            raise HTTPException(status_code=404, detail="Candidate not found")
        
        if not candidate.cv_file_path:
            raise HTTPException(status_code=404, detail="CV file not found")
        
        file_path = Path(candidate.cv_file_path)
        
        if not file_path.exists():
            raise HTTPException(status_code=404, detail="CV file no longer exists")
        
        from fastapi.responses import FileResponse
        
        return FileResponse(
            path=str(file_path),
            filename=f"{candidate.name}_CV.pdf" if candidate.name else "CV.pdf",
            media_type="application/pdf"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error downloading CV for candidate {candidate_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to download CV file")