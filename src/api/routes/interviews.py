from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from loguru import logger

from src.database.database import get_db
from src.database.models import InterviewInvitation as DBInterview, Candidate, JobDescription
from src.models.schemas import (
    InterviewInvitationCreate,
    InterviewInvitation as SchemaInterview,
    InterviewUpdate,
)
from src.agents.orchestrator import orchestrator
from src.agents.interview_agent import interview_agent

router = APIRouter(prefix="/interviews", tags=["Interviews"])


@router.post("/generate", response_model=SchemaInterview, status_code=status.HTTP_201_CREATED)
async def generate_interview_invitation(
    payload: InterviewInvitationCreate,
    db: AsyncSession = Depends(get_db),
):
    """
    Generate an AI-tailored interview invitation (technical, behavioral, final)
    for a candidate and job description, saving it as DRAFT.
    """
    if payload.candidate_id <= 0 or payload.job_description_id <= 0:
        raise HTTPException(status_code=400, detail="Invalid candidate ID or job ID.")

    cand = (await db.execute(select(Candidate).where(Candidate.id == payload.candidate_id))).scalar_one_or_none()
    if not cand:
        raise HTTPException(status_code=404, detail=f"Candidate #{payload.candidate_id} not found.")

    job = (await db.execute(select(JobDescription).where(JobDescription.id == payload.job_description_id))).scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail=f"Job #{payload.job_description_id} not found.")

    recipient_email = cand.email or f"candidate_{cand.id}@example.com"

    subject, body = orchestrator.generate_interview(
        candidate_name=cand.name or "Candidate",
        job_title=job.title,
        interview_type=payload.interview_type,
        scheduled_at=payload.scheduled_at,
        custom_notes=payload.custom_notes,
    )

    invitation = DBInterview(
        candidate_id=cand.id,
        job_description_id=job.id,
        email=recipient_email,
        subject=subject,
        body=body,
        interview_type=payload.interview_type.value,
        status="DRAFT",
        scheduled_at=payload.scheduled_at,
        created_at=datetime.now(timezone.utc),
    )
    db.add(invitation)
    await db.commit()
    await db.refresh(invitation)

    logger.info(f"Generated interview invitation #{invitation.id} for Candidate #{cand.id}")

    return SchemaInterview(
        id=invitation.id,
        candidate_id=invitation.candidate_id,
        job_description_id=invitation.job_description_id,
        candidate_name=cand.name,
        job_title=job.title,
        email=invitation.email,
        subject=invitation.subject,
        body=invitation.body,
        interview_type=invitation.interview_type,
        status=invitation.status,
        scheduled_at=invitation.scheduled_at,
        created_at=invitation.created_at,
    )


@router.post("/send/{interview_id}", response_model=Dict[str, Any])
async def send_interview_invitation(
    interview_id: int,
    db: AsyncSession = Depends(get_db),
):
    """
    Dispatch interview invitation via email (SMTP if configured).
    Updates status to SENT or remains DRAFT with informative feedback.
    """
    if interview_id <= 0:
        raise HTTPException(status_code=400, detail="Invalid interview ID.")

    stmt = select(DBInterview).where(DBInterview.id == interview_id)
    invitation = (await db.execute(stmt)).scalar_one_or_none()
    if not invitation:
        raise HTTPException(status_code=404, detail=f"Interview #{interview_id} not found.")

    result = interview_agent.send_email(
        recipient_email=invitation.email,
        subject=invitation.subject,
        body=invitation.body,
    )

    if result.get("sent"):
        invitation.status = "SENT"
        await db.commit()
        await db.refresh(invitation)

    return {
        "interview_id": invitation.id,
        "status": invitation.status,
        "email": invitation.email,
        **result,
    }


@router.post("/send", response_model=Dict[str, Any])
async def send_interview_invitation_body(
    payload: Dict[str, Any],
    db: AsyncSession = Depends(get_db),
):
    """Convenience endpoint accepting JSON body {'id': int}."""
    interview_id = payload.get("id") or payload.get("interview_id")
    if not interview_id:
        raise HTTPException(status_code=400, detail="Missing interview ID.")
    return await send_interview_invitation(interview_id=int(interview_id), db=db)


@router.get("/", response_model=List[SchemaInterview])
async def list_interviews(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
):
    """List all interview invitations ordered by newest first."""
    stmt = (
        select(DBInterview, Candidate, JobDescription)
        .join(Candidate, DBInterview.candidate_id == Candidate.id)
        .join(JobDescription, DBInterview.job_description_id == JobDescription.id)
        .order_by(DBInterview.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    rows = (await db.execute(stmt)).all()

    results = []
    for inv, cand, job in rows:
        results.append(
            SchemaInterview(
                id=inv.id,
                candidate_id=inv.candidate_id,
                job_description_id=inv.job_description_id,
                candidate_name=cand.name,
                job_title=job.title,
                email=inv.email,
                subject=inv.subject,
                body=inv.body,
                interview_type=inv.interview_type,
                status=inv.status,
                scheduled_at=inv.scheduled_at,
                created_at=inv.created_at,
            )
        )
    return results


@router.get("/{interview_id}", response_model=SchemaInterview)
async def get_interview(
    interview_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Retrieve single interview invitation by ID."""
    if interview_id <= 0:
        raise HTTPException(status_code=400, detail="Invalid interview ID.")

    stmt = (
        select(DBInterview, Candidate, JobDescription)
        .join(Candidate, DBInterview.candidate_id == Candidate.id)
        .join(JobDescription, DBInterview.job_description_id == JobDescription.id)
        .where(DBInterview.id == interview_id)
    )
    row = (await db.execute(stmt)).first()
    if not row:
        raise HTTPException(status_code=404, detail=f"Interview #{interview_id} not found.")

    inv, cand, job = row
    return SchemaInterview(
        id=inv.id,
        candidate_id=inv.candidate_id,
        job_description_id=inv.job_description_id,
        candidate_name=cand.name,
        job_title=job.title,
        email=inv.email,
        subject=inv.subject,
        body=inv.body,
        interview_type=inv.interview_type,
        status=inv.status,
        scheduled_at=inv.scheduled_at,
        created_at=inv.created_at,
    )


@router.put("/{interview_id}", response_model=SchemaInterview)
async def update_interview(
    interview_id: int,
    payload: InterviewUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update interview status, scheduled date, subject, or body."""
    if interview_id <= 0:
        raise HTTPException(status_code=400, detail="Invalid interview ID.")

    stmt = (
        select(DBInterview, Candidate, JobDescription)
        .join(Candidate, DBInterview.candidate_id == Candidate.id)
        .join(JobDescription, DBInterview.job_description_id == JobDescription.id)
        .where(DBInterview.id == interview_id)
    )
    row = (await db.execute(stmt)).first()
    if not row:
        raise HTTPException(status_code=404, detail=f"Interview #{interview_id} not found.")

    inv, cand, job = row

    if payload.status:
        inv.status = payload.status.upper()
    if payload.scheduled_at:
        inv.scheduled_at = payload.scheduled_at
    if payload.subject:
        inv.subject = payload.subject
    if payload.body:
        inv.body = payload.body

    await db.commit()
    await db.refresh(inv)

    return SchemaInterview(
        id=inv.id,
        candidate_id=inv.candidate_id,
        job_description_id=inv.job_description_id,
        candidate_name=cand.name,
        job_title=job.title,
        email=inv.email,
        subject=inv.subject,
        body=inv.body,
        interview_type=inv.interview_type,
        status=inv.status,
        scheduled_at=inv.scheduled_at,
        created_at=inv.created_at,
    )


@router.delete("/{interview_id}", status_code=status.HTTP_200_OK)
async def delete_interview(
    interview_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Delete an interview invitation."""
    if interview_id <= 0:
        raise HTTPException(status_code=400, detail="Invalid interview ID.")

    inv = (await db.execute(select(DBInterview).where(DBInterview.id == interview_id))).scalar_one_or_none()
    if not inv:
        raise HTTPException(status_code=404, detail=f"Interview #{interview_id} not found.")

    await db.delete(inv)
    await db.commit()
    return {"message": f"Interview #{interview_id} deleted successfully."}
