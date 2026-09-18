from typing import Dict, Any
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from src.database.database import get_db
from src.database.models import (
    JobDescription,
    Candidate,
    MatchResult,
    Shortlist,
    InterviewInvitation,
)
from src.models.schemas import DashboardStatsResponse, JobDescriptionResponse, CandidateResponse

router = APIRouter(prefix="/dashboard", tags=["Dashboard Statistics"])


@router.get("/stats", response_model=DashboardStatsResponse)
async def get_dashboard_stats(db: AsyncSession = Depends(get_db)):
    """
    Return live aggregated database metrics and recent activities.
    All numbers are computed dynamically from real database tables.
    """
    # 1. Total Jobs
    jobs_count = (await db.execute(select(func.count(JobDescription.id)))).scalar_one() or 0

    # 2. Total Candidates
    cands_count = (await db.execute(select(func.count(Candidate.id)))).scalar_one() or 0

    # 3. Total Matches
    matches_count = (await db.execute(select(func.count(MatchResult.id)))).scalar_one() or 0

    # 4. Shortlisted Candidates
    shortlist_count = (
        await db.execute(
            select(func.count(Shortlist.id)).where(Shortlist.status == "SHORTLISTED")
        )
    ).scalar_one() or 0

    # 5. Scheduled Interviews (DRAFT, SENT, or COMPLETED)
    interviews_count = (await db.execute(select(func.count(InterviewInvitation.id)))).scalar_one() or 0

    # 6. Recent Jobs (up to 5)
    recent_jobs_stmt = select(JobDescription).order_by(JobDescription.created_at.desc()).limit(5)
    recent_jobs = (await db.execute(recent_jobs_stmt)).scalars().all()

    # 7. Recent Candidates (up to 5)
    recent_cands_stmt = select(Candidate).order_by(Candidate.created_at.desc()).limit(5)
    recent_candidates = (await db.execute(recent_cands_stmt)).scalars().all()

    return DashboardStatsResponse(
        total_jobs=jobs_count,
        total_candidates=cands_count,
        total_matches=matches_count,
        shortlisted_candidates=shortlist_count,
        scheduled_interviews=interviews_count,
        recent_jobs=recent_jobs,
        recent_candidates=recent_candidates,
    )
