from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from loguru import logger

from src.database.database import get_db
from src.database.models import Shortlist as DBShortlist, MatchResult as DBMatchResult, Candidate, JobDescription
from src.models.schemas import (
    ShortlistEntry,
    ShortlistingCriteria,
    ShortlistUpdate,
    MatchResult as SchemaMatchResult,
)
from src.agents.orchestrator import orchestrator

router = APIRouter(prefix="/shortlisting", tags=["Shortlisting Engine"])


@router.post("/{job_id}", response_model=List[ShortlistEntry], status_code=status.HTTP_201_CREATED)
async def generate_shortlist_for_job(
    job_id: int,
    criteria: Optional[ShortlistingCriteria] = None,
    db: AsyncSession = Depends(get_db),
):
    """
    Generate or regenerate ranked shortlist from existing matching results for a job.
    Applies score thresholds and assigns ranks.
    """
    if job_id <= 0:
        raise HTTPException(status_code=400, detail="Invalid job ID.")

    # 1. Verify Job exists
    job = (await db.execute(select(JobDescription).where(JobDescription.id == job_id))).scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail=f"Job description #{job_id} not found.")

    # 2. Fetch match results for this job
    stmt = (
        select(DBMatchResult, Candidate)
        .join(Candidate, DBMatchResult.candidate_id == Candidate.id)
        .where(DBMatchResult.job_description_id == job_id)
        .order_by(DBMatchResult.total_score.desc())
    )
    rows = (await db.execute(stmt)).all()

    if not rows:
        raise HTTPException(
            status_code=400,
            detail=f"No matching results found for Job #{job_id}. Please run AI matching first before generating a shortlist.",
        )

    # 3. Prepare SchemaMatchResults for shortlisting agent
    match_schemas: List[SchemaMatchResult] = []
    cand_map = {}
    for db_m, cand in rows:
        cand_map[cand.id] = cand
        exp = (cand.structured_data or {}).get("total_experience_years", 0.0)
        skills = (cand.structured_data or {}).get("skills", [])
        match_schemas.append(
            SchemaMatchResult(
                id=db_m.id,
                job_description_id=db_m.job_description_id,
                candidate_id=db_m.candidate_id,
                total_score=db_m.total_score,
                score_breakdown=db_m.score_breakdown,
                explanation=db_m.explanation,
                recommendations=db_m.recommendations or [],
                matched_skills=db_m.matched_skills or [],
                missing_skills=db_m.missing_skills or [],
                candidate_name=cand.name,
                candidate_email=cand.email,
                candidate_experience_years=exp,
                created_at=db_m.created_at,
            )
        )

    # 4. Generate ranked shortlist records
    ranked_records = orchestrator.create_shortlist(match_schemas, criteria)

    # 5. Clear previous shortlist for this job and persist new rankings
    await db.execute(delete(DBShortlist).where(DBShortlist.job_description_id == job_id))

    db_shortlists = []
    for rec in ranked_records:
        entry = DBShortlist(
            job_description_id=job_id,
            candidate_id=rec["candidate_id"],
            rank=rec["rank"],
            score=rec["score"],
            status=rec["status"],
            notes=rec["notes"],
            created_at=datetime.now(timezone.utc),
        )
        db.add(entry)
        db_shortlists.append(entry)

    await db.commit()

    # Build response entries
    response_entries: List[ShortlistEntry] = []
    for s in db_shortlists:
        await db.refresh(s)
        cand = cand_map.get(s.candidate_id)
        response_entries.append(
            ShortlistEntry(
                id=s.id,
                job_description_id=s.job_description_id,
                candidate_id=s.candidate_id,
                candidate_name=cand.name if cand else f"Candidate #{s.candidate_id}",
                candidate_email=cand.email if cand else None,
                candidate_skills=(cand.structured_data or {}).get("skills", []) if cand else [],
                candidate_experience_years=(cand.structured_data or {}).get("total_experience_years", 0.0) if cand else 0.0,
                rank=s.rank,
                score=s.score,
                status=s.status,
                notes=s.notes,
                created_at=s.created_at,
            )
        )

    logger.info(f"Generated shortlist of {len(response_entries)} candidates for Job #{job_id}")
    return response_entries


@router.get("/{job_id}", response_model=List[ShortlistEntry])
async def get_shortlist_for_job(
    job_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Retrieve existing shortlist for a job ordered by rank."""
    if job_id <= 0:
        raise HTTPException(status_code=400, detail="Invalid job ID.")

    stmt = (
        select(DBShortlist, Candidate)
        .join(Candidate, DBShortlist.candidate_id == Candidate.id)
        .where(DBShortlist.job_description_id == job_id)
        .order_by(DBShortlist.rank.asc())
    )
    rows = (await db.execute(stmt)).all()

    results: List[ShortlistEntry] = []
    for s, cand in rows:
        results.append(
            ShortlistEntry(
                id=s.id,
                job_description_id=s.job_description_id,
                candidate_id=s.candidate_id,
                candidate_name=cand.name,
                candidate_email=cand.email,
                candidate_skills=(cand.structured_data or {}).get("skills", []),
                candidate_experience_years=(cand.structured_data or {}).get("total_experience_years", 0.0),
                rank=s.rank,
                score=s.score,
                status=s.status,
                notes=s.notes,
                created_at=s.created_at,
            )
        )
    return results


@router.put("/{shortlist_id}", response_model=ShortlistEntry)
async def update_shortlist_entry(
    shortlist_id: int,
    payload: ShortlistUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update candidate shortlist status (SHORTLISTED, REJECTED, REVIEW, PENDING) and notes."""
    if shortlist_id <= 0:
        raise HTTPException(status_code=400, detail="Invalid shortlist ID.")

    stmt = (
        select(DBShortlist, Candidate)
        .join(Candidate, DBShortlist.candidate_id == Candidate.id)
        .where(DBShortlist.id == shortlist_id)
    )
    res = (await db.execute(stmt)).first()
    if not res:
        raise HTTPException(status_code=404, detail=f"Shortlist entry #{shortlist_id} not found.")

    entry, cand = res

    if payload.status:
        entry.status = payload.status.upper()
    if payload.notes is not None:
        entry.notes = payload.notes

    await db.commit()
    await db.refresh(entry)

    return ShortlistEntry(
        id=entry.id,
        job_description_id=entry.job_description_id,
        candidate_id=entry.candidate_id,
        candidate_name=cand.name,
        candidate_email=cand.email,
        candidate_skills=(cand.structured_data or {}).get("skills", []),
        candidate_experience_years=(cand.structured_data or {}).get("total_experience_years", 0.0),
        rank=entry.rank,
        score=entry.score,
        status=entry.status,
        notes=entry.notes,
        created_at=entry.created_at,
    )


@router.delete("/{shortlist_id}", status_code=status.HTTP_200_OK)
async def delete_shortlist_entry(
    shortlist_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Remove a candidate from the shortlist."""
    if shortlist_id <= 0:
        raise HTTPException(status_code=400, detail="Invalid shortlist ID.")

    stmt = select(DBShortlist).where(DBShortlist.id == shortlist_id)
    entry = (await db.execute(stmt)).scalar_one_or_none()
    if not entry:
        raise HTTPException(status_code=404, detail=f"Shortlist entry #{shortlist_id} not found.")

    await db.delete(entry)
    await db.commit()
    return {"message": f"Shortlist entry #{shortlist_id} removed successfully."}
