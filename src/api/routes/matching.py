from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from loguru import logger

from src.database.database import get_db
from src.database.models import JobDescription, Candidate, MatchResult as DBMatchResult
from src.models.schemas import (
    MatchResult as SchemaMatchResult,
    MatchResultsResponse,
    StructuredJobDescription,
    CandidateProfile,
)
from src.agents.orchestrator import orchestrator

router = APIRouter(prefix="/matching", tags=["AI Matching Engine"])


@router.post("/match/{job_id}/{candidate_id}", response_model=SchemaMatchResult, status_code=status.HTTP_200_OK)
async def match_single_pair(
    job_id: int,
    candidate_id: int,
    db: AsyncSession = Depends(get_db),
):
    """
    Run AI matching evaluation for a single candidate against a specific job.
    Saves or updates match result in database and returns full explainable score.
    """
    if job_id <= 0 or candidate_id <= 0:
        raise HTTPException(status_code=400, detail="Invalid job ID or candidate ID.")

    # 1. Load Job
    job = (await db.execute(select(JobDescription).where(JobDescription.id == job_id))).scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail=f"Job description #{job_id} not found.")

    # 2. Load Candidate
    cand = (await db.execute(select(Candidate).where(Candidate.id == candidate_id))).scalar_one_or_none()
    if not cand:
        raise HTTPException(status_code=404, detail=f"Candidate #{candidate_id} not found.")

    # 3. Parse profiles
    job_struct = StructuredJobDescription.model_validate(job.structured_data) if job.structured_data else orchestrator.process_job(job.title, job.description)
    cand_profile = CandidateProfile.model_validate(cand.structured_data) if cand.structured_data else CandidateProfile(name=cand.name)

    # 4. Run match
    result = orchestrator.match_pair(
        job_struct=job_struct,
        candidate_profile=cand_profile,
        job_id=job.id,
        candidate_id=cand.id,
    )

    # 5. Persist or update in DB
    existing_match = (
        await db.execute(
            select(DBMatchResult).where(
                DBMatchResult.job_description_id == job_id,
                DBMatchResult.candidate_id == candidate_id,
            )
        )
    ).scalar_one_or_none()

    if existing_match:
        existing_match.total_score = result.total_score
        existing_match.score_breakdown = result.score_breakdown.model_dump()
        existing_match.explanation = result.explanation
        existing_match.recommendations = result.recommendations
        existing_match.matched_skills = result.matched_skills
        existing_match.missing_skills = result.missing_skills
        await db.commit()
        await db.refresh(existing_match)
        result.id = existing_match.id
        result.created_at = existing_match.created_at
    else:
        new_match = DBMatchResult(
            job_description_id=job_id,
            candidate_id=candidate_id,
            total_score=result.total_score,
            score_breakdown=result.score_breakdown.model_dump(),
            explanation=result.explanation,
            recommendations=result.recommendations,
            matched_skills=result.matched_skills,
            missing_skills=result.missing_skills,
            created_at=datetime.now(timezone.utc),
        )
        db.add(new_match)
        await db.commit()
        await db.refresh(new_match)
        result.id = new_match.id
        result.created_at = new_match.created_at

    return result


@router.post("/match-job/{job_id}", response_model=MatchResultsResponse, status_code=status.HTTP_200_OK)
async def match_all_candidates_for_job(
    job_id: int,
    db: AsyncSession = Depends(get_db),
):
    """
    CRITICAL ENDPOINT: Match all completed candidates against a job description.
    MUST be called via POST.
    Computes explainable scores, saves results, and returns ordered matches.
    """
    if job_id <= 0:
        raise HTTPException(status_code=400, detail="Invalid job ID.")

    # 1. Load Job
    job = (await db.execute(select(JobDescription).where(JobDescription.id == job_id))).scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail=f"Job description #{job_id} not found.")

    # 2. Load Candidates (all completed or pending)
    cands_result = await db.execute(select(Candidate).where(Candidate.processing_status != "FAILED"))
    candidates = cands_result.scalars().all()

    if not candidates:
        return MatchResultsResponse(
            job_id=job.id,
            job_title=job.title,
            total_matches=0,
            average_score=0.0,
            results=[],
        )

    # 3. Prepare structures
    job_struct = StructuredJobDescription.model_validate(job.structured_data) if job.structured_data else orchestrator.process_job(job.title, job.description)

    cand_inputs = []
    for c in candidates:
        profile = CandidateProfile.model_validate(c.structured_data) if c.structured_data else CandidateProfile(name=c.name)
        cand_inputs.append({"id": c.id, "profile": profile})

    # 4. Run matching
    matches: List[SchemaMatchResult] = orchestrator.run_job_matching(
        job_struct=job_struct,
        candidates_data=cand_inputs,
        job_id=job.id,
    )

    # 5. Persist results
    # Remove older matches for this job to maintain clean state
    await db.execute(delete(DBMatchResult).where(DBMatchResult.job_description_id == job.id))

    db_entries = []
    for m in matches:
        db_m = DBMatchResult(
            job_description_id=job.id,
            candidate_id=m.candidate_id,
            total_score=m.total_score,
            score_breakdown=m.score_breakdown.model_dump(),
            explanation=m.explanation,
            recommendations=m.recommendations,
            matched_skills=m.matched_skills,
            missing_skills=m.missing_skills,
            created_at=datetime.now(timezone.utc),
        )
        db.add(db_m)
        db_entries.append(db_m)

    await db.commit()

    # Assign saved IDs
    for idx, db_m in enumerate(db_entries):
        await db.refresh(db_m)
        matches[idx].id = db_m.id
        matches[idx].created_at = db_m.created_at

    avg_score = round(sum(m.total_score for m in matches) / len(matches), 2) if matches else 0.0

    logger.info(f"Completed AI matching for Job #{job.id} '{job.title}': {len(matches)} candidates matched (Avg: {avg_score}%)")

    return MatchResultsResponse(
        job_id=job.id,
        job_title=job.title,
        total_matches=len(matches),
        average_score=avg_score,
        results=matches,
    )


@router.post("/match-candidate/{candidate_id}", response_model=List[SchemaMatchResult], status_code=status.HTTP_200_OK)
async def match_candidate_against_all_jobs(
    candidate_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Match a single candidate against all available job descriptions."""
    if candidate_id <= 0:
        raise HTTPException(status_code=400, detail="Invalid candidate ID.")

    cand = (await db.execute(select(Candidate).where(Candidate.id == candidate_id))).scalar_one_or_none()
    if not cand:
        raise HTTPException(status_code=404, detail=f"Candidate #{candidate_id} not found.")

    jobs = (await db.execute(select(JobDescription))).scalars().all()
    cand_profile = CandidateProfile.model_validate(cand.structured_data) if cand.structured_data else CandidateProfile(name=cand.name)

    results: List[SchemaMatchResult] = []
    for job in jobs:
        job_struct = StructuredJobDescription.model_validate(job.structured_data) if job.structured_data else orchestrator.process_job(job.title, job.description)
        m = orchestrator.match_pair(job_struct=job_struct, candidate_profile=cand_profile, job_id=job.id, candidate_id=cand.id)
        results.append(m)

    results.sort(key=lambda x: x.total_score, reverse=True)
    return results


@router.get("/results/{job_id}", response_model=MatchResultsResponse)
async def get_match_results_for_job(
    job_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get stored match results for a job without re-running computation."""
    if job_id <= 0:
        raise HTTPException(status_code=400, detail="Invalid job ID.")

    job = (await db.execute(select(JobDescription).where(JobDescription.id == job_id))).scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail=f"Job description #{job_id} not found.")

    stmt = (
        select(DBMatchResult, Candidate)
        .join(Candidate, DBMatchResult.candidate_id == Candidate.id)
        .where(DBMatchResult.job_description_id == job_id)
        .order_by(DBMatchResult.total_score.desc())
    )
    rows = (await db.execute(stmt)).all()

    results: List[SchemaMatchResult] = []
    for db_m, cand in rows:
        exp_years = (cand.structured_data or {}).get("total_experience_years", 0.0)
        results.append(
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
                candidate_experience_years=exp_years,
                created_at=db_m.created_at,
            )
        )

    avg_score = round(sum(r.total_score for r in results) / len(results), 2) if results else 0.0

    return MatchResultsResponse(
        job_id=job.id,
        job_title=job.title,
        total_matches=len(results),
        average_score=avg_score,
        results=results,
    )
