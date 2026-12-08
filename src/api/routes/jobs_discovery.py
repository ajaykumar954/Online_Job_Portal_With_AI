from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.database import get_db
from src.database.models import (
    Application,
    CandidateUserProfile,
    Company,
    JobDescription,
    Resume,
    SavedJob,
    User,
)
from src.utils.portal_helpers import (
    _parse_salary_number,
    compute_portal_job_match,
    serialize_job_card,
)
from src.utils.security import get_optional_user

router = APIRouter(prefix="/jobs", tags=["Job Discovery"])


@router.get("/discover")
async def discover_jobs(
    q: Optional[str] = Query(default=None),
    location: Optional[str] = Query(default=None),
    experience_level: Optional[str] = Query(default=None),
    salary_min: Optional[float] = Query(default=None),
    employment_type: Optional[str] = Query(default=None),
    work_mode: Optional[str] = Query(default=None),
    sort_by: str = Query(default="latest"),  # latest, relevance, salary
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=50),
    current_user: Optional[User] = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Search, filter, and sort active job postings with optional candidate AI match context."""
    stmt = (
        select(JobDescription, Company)
        .outerjoin(Company, JobDescription.company_id == Company.id)
        .where(JobDescription.status == "ACTIVE")
        .order_by(JobDescription.created_at.desc())
    )
    rows = (await db.execute(stmt)).all()

    saved_ids: set = set()
    app_map: Dict[int, Application] = {}
    cand_profile = None
    primary_resume = None

    if current_user and current_user.role == "candidate":
        saved_rows = (
            await db.execute(select(SavedJob.job_id).where(SavedJob.user_id == current_user.id))
        ).scalars().all()
        saved_ids = set(saved_rows)

        apps = (
            await db.execute(select(Application).where(Application.candidate_id == current_user.id))
        ).scalars().all()
        app_map = {a.job_id: a for a in apps}

        cand_profile = (
            await db.execute(select(CandidateUserProfile).where(CandidateUserProfile.user_id == current_user.id))
        ).scalar_one_or_none()
        primary_resume = (
            await db.execute(
                select(Resume)
                .where(Resume.user_id == current_user.id)
                .order_by(Resume.is_primary.desc(), Resume.created_at.desc())
            )
        ).scalars().first()

    cards: List[Dict[str, Any]] = []
    q_norm = q.strip().lower() if q else None
    loc_norm = location.strip().lower() if location else None
    exp_norm = experience_level.strip().upper() if experience_level else None
    emp_norm = employment_type.strip().lower() if employment_type else None
    mode_norm = work_mode.strip().lower() if work_mode else None

    resume_parsed = primary_resume.parsed_data if primary_resume else None

    for job, company in rows:
        card = serialize_job_card(
            job=job,
            company=company,
            saved_job_ids=saved_ids,
            application_map=app_map,
        )

        # Text search: job title, company, skills, description
        if q_norm:
            haystack = " ".join(
                [
                    card["title"].lower(),
                    card["company_name"].lower(),
                    " ".join(str(s).lower() for s in card["required_skills"]),
                    card["description"].lower(),
                ]
            )
            if q_norm not in haystack:
                continue

        if loc_norm and loc_norm not in card["location"].lower():
            continue

        if exp_norm and exp_norm != "ALL" and exp_norm != card["experience_level"].upper():
            continue

        if emp_norm and emp_norm != "all" and emp_norm not in card["employment_type"].lower():
            continue

        if mode_norm and mode_norm != "all" and mode_norm not in card["work_mode"].lower():
            continue

        if salary_min is not None and salary_min > 0:
            sal_num = _parse_salary_number(card["salary_range"])
            if sal_num < salary_min:
                continue

        if current_user and current_user.role == "candidate":
            card["match"] = compute_portal_job_match(
                job=job,
                user=current_user,
                cand_profile=cand_profile,
                resume_parsed=resume_parsed,
            )

        cards.append(card)

    # Sort
    if sort_by == "salary":
        cards.sort(key=lambda c: c.get("salary_numeric", 0.0), reverse=True)
    elif sort_by == "relevance":
        if current_user and current_user.role == "candidate":
            cards.sort(key=lambda c: (c.get("match") or {}).get("match_percentage", 0.0), reverse=True)
        elif q_norm:
            cards.sort(key=lambda c: (q_norm in c["title"].lower(), c["created_at"]), reverse=True)

    total = len(cards)
    start = (page - 1) * page_size
    end = start + page_size
    paged = cards[start:end]

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
        "jobs": paged,
    }


@router.get("/{job_id}/detail")
async def get_job_detail(
    job_id: int,
    current_user: Optional[User] = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Return full job & company information with optional candidate AI match breakdown."""
    row = (
        await db.execute(
            select(JobDescription, Company)
            .outerjoin(Company, JobDescription.company_id == Company.id)
            .where(JobDescription.id == job_id)
        )
    ).first()
    if not row:
        raise HTTPException(status_code=404, detail=f"Job #{job_id} not found.")

    job, company = row
    saved_ids: set = set()
    app_map: Dict[int, Application] = {}
    match_info = None

    if current_user and current_user.role == "candidate":
        saved = (
            await db.execute(
                select(SavedJob).where(SavedJob.user_id == current_user.id, SavedJob.job_id == job_id)
            )
        ).scalar_one_or_none()
        if saved:
            saved_ids.add(job_id)

        app = (
            await db.execute(
                select(Application).where(Application.candidate_id == current_user.id, Application.job_id == job_id)
            )
        ).scalar_one_or_none()
        if app:
            app_map[job_id] = app

        cand_profile = (
            await db.execute(select(CandidateUserProfile).where(CandidateUserProfile.user_id == current_user.id))
        ).scalar_one_or_none()
        primary_resume = (
            await db.execute(
                select(Resume)
                .where(Resume.user_id == current_user.id)
                .order_by(Resume.is_primary.desc(), Resume.created_at.desc())
            )
        ).scalars().first()
        match_info = compute_portal_job_match(
            job=job,
            user=current_user,
            cand_profile=cand_profile,
            resume_parsed=primary_resume.parsed_data if primary_resume else None,
        )

    return serialize_job_card(
        job=job,
        company=company,
        saved_job_ids=saved_ids,
        application_map=app_map,
        match_info=match_info,
    )
