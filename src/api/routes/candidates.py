from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from loguru import logger

from src.database.database import get_db
from src.database.models import Candidate, ProcessingBatch
from src.models.schemas import (
    CandidateResponse,
    CVUploadResponse,
    CandidateProfile,
)
from src.agents.orchestrator import orchestrator
from src.utils.file_utils import save_uploaded_file

router = APIRouter(prefix="/candidates", tags=["Candidates"])


@router.post("/upload-cv", response_model=CVUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_candidate_cv(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """
    Upload a single candidate CV (PDF, DOCX, or TXT).
    Processes with NLP, extracts skills, experience, education, contact info,
    calculates experience level, and saves candidate to database.
    """
    try:
        orig_name, file_path, file_size = await save_uploaded_file(file)

        # Parse CV using agent
        try:
            profile: CandidateProfile = orchestrator.process_cv(
                file_path=file_path,
                original_filename=orig_name,
            )
            proc_status = "COMPLETED"
            message = "CV parsed and structured successfully."
        except Exception as parse_err:
            logger.error(f"Error extracting structure from '{orig_name}': {parse_err}")
            profile = CandidateProfile(
                name=orig_name.rsplit(".", 1)[0].replace("_", " ").title(),
                summary=f"Extraction failed: {str(parse_err)}",
            )
            proc_status = "FAILED"
            message = f"CV saved but parsing encountered error: {str(parse_err)}"

        candidate = Candidate(
            name=profile.name,
            email=profile.contact_info.email,
            phone=profile.contact_info.phone,
            file_name=orig_name,
            file_path=file_path,
            structured_data=profile.model_dump(),
            processing_status=proc_status,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )

        db.add(candidate)
        await db.commit()
        await db.refresh(candidate)

        profile.id = candidate.id

        logger.info(f"Saved Candidate #{candidate.id} '{candidate.name}' ({proc_status})")

        return CVUploadResponse(
            candidate_id=candidate.id,
            name=candidate.name,
            email=candidate.email,
            file_name=candidate.file_name,
            processing_status=candidate.processing_status,
            message=message,
            profile=profile,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unhandled error in CV upload: {e}")
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"CV upload failed: {str(e)}")


@router.post("/batch-upload", response_model=List[CVUploadResponse], status_code=status.HTTP_201_CREATED)
async def batch_upload_cvs(
    files: List[UploadFile] = File(...),
    db: AsyncSession = Depends(get_db),
):
    """
    Upload and parse multiple CV documents concurrently.
    Individual file failures do not crash the batch.
    """
    if not files:
        raise HTTPException(status_code=400, detail="No files provided in batch upload.")

    results: List[CVUploadResponse] = []

    # Create batch record
    batch = ProcessingBatch(
        batch_type="CV_UPLOAD",
        total_items=len(files),
        processed_items=0,
        status="PROCESSING",
        created_at=datetime.now(timezone.utc),
    )
    db.add(batch)
    await db.commit()
    await db.refresh(batch)

    for file in files:
        try:
            orig_name, file_path, _ = await save_uploaded_file(file)
            try:
                profile = orchestrator.process_cv(file_path=file_path, original_filename=orig_name)
                proc_status = "COMPLETED"
                msg = "Processed successfully."
            except Exception as pe:
                profile = CandidateProfile(
                    name=orig_name.rsplit(".", 1)[0].replace("_", " ").title(),
                    summary=f"Parsing error: {str(pe)}"
                )
                proc_status = "FAILED"
                msg = f"Failed to parse CV content: {str(pe)}"

            cand = Candidate(
                name=profile.name,
                email=profile.contact_info.email,
                phone=profile.contact_info.phone,
                file_name=orig_name,
                file_path=file_path,
                structured_data=profile.model_dump(),
                processing_status=proc_status,
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc),
            )
            db.add(cand)
            await db.commit()
            await db.refresh(cand)

            profile.id = cand.id
            batch.processed_items += 1

            results.append(
                CVUploadResponse(
                    candidate_id=cand.id,
                    name=cand.name,
                    email=cand.email,
                    file_name=cand.file_name,
                    processing_status=cand.processing_status,
                    message=msg,
                    profile=profile,
                )
            )
        except Exception as e:
            logger.error(f"Failed to process file '{file.filename}' in batch: {e}")
            batch.processed_items += 1

    batch.status = "COMPLETED"
    batch.completed_at = datetime.now(timezone.utc)
    await db.commit()

    return results


@router.get("/", response_model=List[CandidateResponse])
async def list_candidates(
    skip: int = 0,
    limit: int = 100,
    status_filter: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    """List candidates with optional status filter, newest first."""
    stmt = select(Candidate).order_by(Candidate.created_at.desc())
    if status_filter:
        stmt = stmt.where(Candidate.processing_status == status_filter.upper())
    stmt = stmt.offset(skip).limit(limit)

    result = await db.execute(stmt)
    return result.scalars().all()


@router.get("/{candidate_id}", response_model=CandidateResponse)
async def get_candidate(
    candidate_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get single candidate by ID with full structured profile."""
    if candidate_id <= 0:
        raise HTTPException(status_code=400, detail="Invalid candidate ID.")

    stmt = select(Candidate).where(Candidate.id == candidate_id)
    result = await db.execute(stmt)
    cand = result.scalar_one_or_none()
    if not cand:
        raise HTTPException(status_code=404, detail=f"Candidate #{candidate_id} not found.")
    return cand


@router.delete("/{candidate_id}", status_code=status.HTTP_200_OK)
async def delete_candidate(
    candidate_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Delete candidate and their associated match results."""
    if candidate_id <= 0:
        raise HTTPException(status_code=400, detail="Invalid candidate ID.")

    stmt = select(Candidate).where(Candidate.id == candidate_id)
    result = await db.execute(stmt)
    cand = result.scalar_one_or_none()
    if not cand:
        raise HTTPException(status_code=404, detail=f"Candidate #{candidate_id} not found.")

    await db.delete(cand)
    await db.commit()
    logger.info(f"Deleted Candidate #{candidate_id}")
    return {"message": f"Candidate #{candidate_id} deleted successfully.", "id": candidate_id}
