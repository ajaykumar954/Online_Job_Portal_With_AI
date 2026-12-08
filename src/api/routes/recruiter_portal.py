from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.agents.interview_agent import interview_agent
from src.agents.orchestrator import orchestrator
from src.database.database import get_db
from src.database.models import (
    Application,
    Company,
    InterviewInvitation,
    JobDescription,
    RecruiterNote,
    RecruiterProfile,
    User,
)
from src.models.schemas import (
    ApplicationStatusUpdate,
    BulkShortlistRequest,
    InterviewUpdate,
    PortalInterviewCreate,
    PortalJobCreate,
    PortalJobUpdate,
    RecruiterNoteCreate,
    RecruiterProfileUpdate,
)
from src.utils.portal_helpers import (
    extract_resume_preview_text,
    serialize_job_card,
    serve_stored_resume,
)
from src.utils.security import create_notification, require_recruiter

router = APIRouter(prefix="/recruiter", tags=["Recruiter Portal"])


async def _get_recruiter_context(db: AsyncSession, user: User) -> tuple[RecruiterProfile, Optional[Company]]:
    rec_prof = (
        await db.execute(select(RecruiterProfile).where(RecruiterProfile.user_id == user.id))
    ).scalar_one_or_none()
    if not rec_prof:
        rec_prof = RecruiterProfile(user_id=user.id)
        db.add(rec_prof)
        await db.flush()

    company = None
    if rec_prof.company_id:
        company = (await db.execute(select(Company).where(Company.id == rec_prof.company_id))).scalar_one_or_none()
    if not company:
        company = (
            await db.execute(select(Company).where(Company.owner_recruiter_id == user.id))
        ).scalar_one_or_none()
        if company:
            rec_prof.company_id = company.id
            await db.flush()
    return rec_prof, company


async def _get_owned_job(db: AsyncSession, job_id: int, recruiter_id: int) -> JobDescription:
    job = (
        await db.execute(
            select(JobDescription).where(JobDescription.id == job_id, JobDescription.recruiter_id == recruiter_id)
        )
    ).scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail=f"Job #{job_id} not found for your recruiter account.")
    return job


async def _get_owned_application(db: AsyncSession, application_id: int, recruiter_id: int) -> tuple[Application, JobDescription]:
    row = (
        await db.execute(
            select(Application, JobDescription)
            .join(JobDescription, Application.job_id == JobDescription.id)
            .where(Application.id == application_id, JobDescription.recruiter_id == recruiter_id)
        )
    ).first()
    if not row:
        raise HTTPException(status_code=404, detail="Application not found or access denied.")
    return row


def _serialize_applicant(
    app_obj: Application,
    job: JobDescription,
    cand_user: User,
    notes: Optional[List[RecruiterNote]] = None,
) -> Dict[str, Any]:
    snap = app_obj.resume_snapshot or {}
    cand_prof = snap.get("candidate_profile") or {}
    parsed = snap.get("parsed_data") or {}
    contact = parsed.get("contact_info") or {}

    skills = cand_prof.get("skills") or parsed.get("skills") or []
    if isinstance(skills, dict):
        skills = [s for k in ("technical", "tools", "languages", "domain", "soft") for s in (skills.get(k) or [])]

    education = cand_prof.get("education") or parsed.get("education") or []
    work_exp = cand_prof.get("work_experience") or parsed.get("work_experience") or []
    projects = cand_prof.get("projects") or parsed.get("projects") or []
    certifications = cand_prof.get("certifications") or parsed.get("certifications") or []
    exp_years = cand_prof.get("total_experience_years")
    if exp_years is None:
        exp_years = parsed.get("total_experience_years", 0.0)

    return {
        "id": app_obj.id,
        "application_id": app_obj.id,
        "job_id": job.id,
        "job_title": job.title,
        "candidate_id": cand_user.id,
        "candidate_name": cand_prof.get("full_name") or cand_user.full_name,
        "candidate_email": cand_prof.get("email") or cand_user.email,
        "candidate_phone": cand_prof.get("phone") or contact.get("phone"),
        "candidate_location": cand_prof.get("location"),
        "candidate_headline": cand_prof.get("headline"),
        "candidate_summary": cand_prof.get("summary") or parsed.get("summary"),
        "skills": list(skills),
        "education": list(education),
        "work_experience": list(work_exp),
        "projects": list(projects),
        "certifications": list(certifications),
        "total_experience_years": float(exp_years or 0.0),
        "experience_level": cand_prof.get("experience_level") or parsed.get("experience_level") or "FRESHER",
        "resume_id": app_obj.resume_id,
        "resume_file_name": app_obj.resume_file_name,
        "cover_letter": app_obj.cover_letter,
        "ai_match_score": app_obj.ai_match_score,
        "ai_match_details": app_obj.ai_match_details,
        "status": app_obj.status,
        "recruiter_feedback": app_obj.recruiter_feedback,
        "reapplication_allowed": app_obj.reapplication_allowed,
        "applied_at": app_obj.applied_at,
        "updated_at": app_obj.updated_at,
        "notes": [
            {
                "id": n.id,
                "note": n.note,
                "created_at": n.created_at,
            }
            for n in (notes or [])
        ],
    }


async def _notify_candidate_status_change(db: AsyncSession, app_obj: Application, job: JobDescription, new_status: str) -> None:
    title_map = {
        "UNDER_REVIEW": "Application Under Review",
        "SHORTLISTED": "You Have Been Shortlisted!",
        "INTERVIEW_SCHEDULED": "Interview Scheduled",
        "SELECTED": "Congratulations! Application Selected",
        "REJECTED": "Application Status Update",
    }
    msg_map = {
        "UNDER_REVIEW": f"Your application for '{job.title}' is now under review by the hiring team.",
        "SHORTLISTED": f"Great news! You have been shortlisted for '{job.title}'.",
        "INTERVIEW_SCHEDULED": f"An interview has been scheduled for your '{job.title}' application.",
        "SELECTED": f"Congratulations! You have been selected for '{job.title}'.",
        "REJECTED": f"Thank you for applying to '{job.title}'. Your application was not moved forward at this time.",
    }
    if new_status in title_map:
        notif_type = "success" if new_status in {"SHORTLISTED", "SELECTED", "INTERVIEW_SCHEDULED"} else ("warning" if new_status == "REJECTED" else "info")
        await create_notification(
            db=db,
            user_id=app_obj.candidate_id,
            role="candidate",
            title=title_map[new_status],
            message=msg_map[new_status],
            notif_type=notif_type,
            related_entity_type="application",
            related_entity_id=app_obj.id,
        )


# ==============================================================================
# Dashboard & Profile
# ==============================================================================

@router.get("/dashboard")
async def get_recruiter_dashboard(
    current_user: User = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    _, company = await _get_recruiter_context(db, current_user)

    jobs = (
        await db.execute(
            select(JobDescription)
            .where(JobDescription.recruiter_id == current_user.id)
            .order_by(JobDescription.created_at.desc())
        )
    ).scalars().all()

    app_rows = (
        await db.execute(
            select(Application, JobDescription, User)
            .join(JobDescription, Application.job_id == JobDescription.id)
            .join(User, Application.candidate_id == User.id)
            .where(JobDescription.recruiter_id == current_user.id)
            .order_by(Application.applied_at.desc())
        )
    ).all()

    counts = {
        "APPLIED": 0,
        "UNDER_REVIEW": 0,
        "SHORTLISTED": 0,
        "INTERVIEW_SCHEDULED": 0,
        "SELECTED": 0,
        "REJECTED": 0,
        "WITHDRAWN": 0,
    }
    job_app_counts: Dict[int, int] = {}
    for app_obj, job, _ in app_rows:
        if app_obj.status in counts:
            counts[app_obj.status] += 1
        if app_obj.status != "WITHDRAWN":
            job_app_counts[job.id] = job_app_counts.get(job.id, 0) + 1

    active_jobs = sum(1 for j in jobs if getattr(j, "status", "ACTIVE") == "ACTIVE")
    total_apps = sum(v for k, v in counts.items() if k != "WITHDRAWN")

    return {
        "recruiter_name": current_user.full_name,
        "company_name": company.name if company else None,
        "total_jobs_posted": len(jobs),
        "active_jobs": active_jobs,
        "total_applications": total_apps,
        "new_applications": counts["APPLIED"],
        "under_review_count": counts["UNDER_REVIEW"],
        "shortlisted_count": counts["SHORTLISTED"],
        "rejected_count": counts["REJECTED"],
        "interview_scheduled_count": counts["INTERVIEW_SCHEDULED"],
        "selected_count": counts["SELECTED"],
        "recent_jobs": [
            serialize_job_card(job=j, company=company, applicants_count=job_app_counts.get(j.id, 0))
            for j in jobs[:5]
        ],
        "recent_applications": [
            _serialize_applicant(app_obj=a, job=j, cand_user=u)
            for a, j, u in app_rows[:6]
            if a.status != "WITHDRAWN"
        ],
    }


@router.get("/profile")
async def get_recruiter_profile(
    current_user: User = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    rec_prof, company = await _get_recruiter_context(db, current_user)
    await db.commit()
    return {
        "user_id": current_user.id,
        "full_name": current_user.full_name,
        "email": current_user.email,
        "job_title": rec_prof.job_title,
        "phone": rec_prof.phone,
        "department": rec_prof.department,
        "company": {
            "id": company.id,
            "name": company.name,
            "website": company.website,
            "industry": company.industry,
            "description": company.description,
            "location": company.location,
            "logo_url": company.logo_url,
        } if company else None,
    }


@router.put("/profile")
async def update_recruiter_profile(
    payload: RecruiterProfileUpdate,
    current_user: User = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    rec_prof, company = await _get_recruiter_context(db, current_user)

    if payload.full_name and payload.full_name.strip():
        current_user.full_name = payload.full_name.strip()
    if payload.job_title is not None:
        rec_prof.job_title = payload.job_title
    if payload.phone is not None:
        rec_prof.phone = payload.phone
    if payload.department is not None:
        rec_prof.department = payload.department

    if not company:
        company = Company(
            owner_recruiter_id=current_user.id,
            name=(payload.company_name or f"{current_user.full_name}'s Company").strip(),
        )
        db.add(company)
        await db.flush()
        rec_prof.company_id = company.id

    if payload.company_name and payload.company_name.strip():
        company.name = payload.company_name.strip()
    if payload.company_website is not None:
        company.website = payload.company_website
    if payload.company_industry is not None:
        company.industry = payload.company_industry
    if payload.company_description is not None:
        company.description = payload.company_description
    if payload.company_location is not None:
        company.location = payload.company_location
    if payload.company_logo_url is not None:
        company.logo_url = payload.company_logo_url

    # Propagate updated company name to recruiter's jobs
    rec_jobs = (
        await db.execute(select(JobDescription).where(JobDescription.recruiter_id == current_user.id))
    ).scalars().all()
    for j in rec_jobs:
        j.company_id = company.id
        j.company_name = company.name

    await db.commit()
    return await get_recruiter_profile(current_user=current_user, db=db)


# ==============================================================================
# Jobs Management (Ownership Protected)
# ==============================================================================

@router.get("/jobs")
async def list_recruiter_jobs(
    current_user: User = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
) -> List[Dict[str, Any]]:
    _, company = await _get_recruiter_context(db, current_user)
    jobs = (
        await db.execute(
            select(JobDescription)
            .where(JobDescription.recruiter_id == current_user.id)
            .order_by(JobDescription.created_at.desc())
        )
    ).scalars().all()

    counts_rows = (
        await db.execute(
            select(Application.job_id, func.count(Application.id))
            .join(JobDescription, Application.job_id == JobDescription.id)
            .where(JobDescription.recruiter_id == current_user.id, Application.status != "WITHDRAWN")
            .group_by(Application.job_id)
        )
    ).all()
    counts_map = {jid: cnt for jid, cnt in counts_rows}

    return [serialize_job_card(job=j, company=company, applicants_count=counts_map.get(j.id, 0)) for j in jobs]


@router.post("/jobs", status_code=status.HTTP_201_CREATED)
async def create_recruiter_job(
    payload: PortalJobCreate,
    current_user: User = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    _, company = await _get_recruiter_context(db, current_user)
    structured = orchestrator.process_job(title=payload.title.strip(), description=payload.description.strip())
    reqs = structured.requirements

    location = payload.location or reqs.location or (company.location if company else None) or "Remote / Flexible"
    salary_range = payload.salary_range or reqs.salary_range
    employment_type = payload.employment_type or reqs.employment_type or "Full-time"
    work_mode = payload.work_mode or reqs.remote_work or "On-site"
    exp_level = (payload.experience_level or reqs.experience_level.value or "MID").upper()
    job_status = payload.status.upper() if payload.status.upper() in {"ACTIVE", "CLOSED"} else "ACTIVE"

    job = JobDescription(
        title=payload.title.strip(),
        description=payload.description.strip(),
        structured_data=structured.model_dump(),
        recruiter_id=current_user.id,
        company_id=company.id if company else None,
        company_name=company.name if company else None,
        location=location,
        salary_range=salary_range,
        employment_type=employment_type,
        work_mode=work_mode,
        experience_level=exp_level,
        status=job_status,
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)
    return serialize_job_card(job=job, company=company, applicants_count=0)


@router.put("/jobs/{job_id}")
async def update_recruiter_job(
    job_id: int,
    payload: PortalJobUpdate,
    current_user: User = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    _, company = await _get_recruiter_context(db, current_user)
    job = await _get_owned_job(db, job_id, current_user.id)

    if payload.title is not None:
        job.title = payload.title.strip()
    if payload.description is not None:
        job.description = payload.description.strip()

    structured = orchestrator.process_job(title=job.title, description=job.description)
    job.structured_data = structured.model_dump()

    if payload.location is not None:
        job.location = payload.location
    if payload.salary_range is not None:
        job.salary_range = payload.salary_range
    if payload.employment_type is not None:
        job.employment_type = payload.employment_type
    if payload.work_mode is not None:
        job.work_mode = payload.work_mode
    if payload.experience_level is not None:
        job.experience_level = payload.experience_level.upper()
    if payload.status is not None and payload.status.upper() in {"ACTIVE", "CLOSED"}:
        job.status = payload.status.upper()

    await db.commit()
    await db.refresh(job)
    return serialize_job_card(job=job, company=company)


@router.patch("/jobs/{job_id}/status")
async def toggle_job_status(
    job_id: int,
    status_value: str = Query(..., alias="status"),
    current_user: User = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
):
    job = await _get_owned_job(db, job_id, current_user.id)
    new_status = status_value.strip().upper()
    if new_status not in {"ACTIVE", "CLOSED"}:
        raise HTTPException(status_code=400, detail="Job status must be ACTIVE or CLOSED.")
    job.status = new_status
    await db.commit()
    return {"id": job.id, "status": job.status}


@router.delete("/jobs/{job_id}")
async def delete_recruiter_job(
    job_id: int,
    current_user: User = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
):
    job = await _get_owned_job(db, job_id, current_user.id)
    await db.delete(job)
    await db.commit()
    return {"message": f"Job #{job_id} deleted successfully.", "id": job_id}


# ==============================================================================
# Applicant Management & Resume Access (Strict Ownership)
# ==============================================================================

@router.get("/applicants")
async def list_all_applicants(
    job_id: Optional[int] = Query(default=None),
    status_filter: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
    current_user: User = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
) -> List[Dict[str, Any]]:
    """List applicants strictly for jobs owned by the authenticated recruiter."""
    stmt = (
        select(Application, JobDescription, User)
        .join(JobDescription, Application.job_id == JobDescription.id)
        .join(User, Application.candidate_id == User.id)
        .where(JobDescription.recruiter_id == current_user.id)
        .order_by(Application.ai_match_score.desc(), Application.applied_at.desc())
    )
    if job_id is not None:
        stmt = stmt.where(JobDescription.id == job_id)
    if status_filter and status_filter.upper() != "ALL":
        stmt = stmt.where(Application.status == status_filter.upper())

    rows = (await db.execute(stmt)).all()
    app_ids = [a.id for a, _, _ in rows]
    notes_map: Dict[int, List[RecruiterNote]] = {}
    if app_ids:
        all_notes = (
            await db.execute(
                select(RecruiterNote)
                .where(RecruiterNote.application_id.in_(app_ids), RecruiterNote.recruiter_id == current_user.id)
                .order_by(RecruiterNote.created_at.desc())
            )
        ).scalars().all()
        for n in all_notes:
            notes_map.setdefault(n.application_id, []).append(n)

    q_norm = q.strip().lower() if q else None
    results: List[Dict[str, Any]] = []
    for app_obj, job, cand_user in rows:
        item = _serialize_applicant(app_obj, job, cand_user, notes=notes_map.get(app_obj.id, []))
        if q_norm:
            haystack = " ".join(
                [
                    str(item["candidate_name"]).lower(),
                    str(item["candidate_email"]).lower(),
                    " ".join(str(s).lower() for s in item["skills"]),
                    job.title.lower(),
                ]
            )
            if q_norm not in haystack:
                continue
        results.append(item)
    return results


@router.get("/jobs/{job_id}/applicants")
async def list_job_applicants(
    job_id: int,
    status_filter: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
    current_user: User = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
) -> List[Dict[str, Any]]:
    await _get_owned_job(db, job_id, current_user.id)
    return await list_all_applicants(
        job_id=job_id,
        status_filter=status_filter,
        q=q,
        current_user=current_user,
        db=db,
    )


@router.get("/applications/{application_id}")
async def get_applicant_detail(
    application_id: int,
    mark_under_review: bool = Query(default=False),
    current_user: User = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    app_obj, job = await _get_owned_application(db, application_id, current_user.id)
    cand_user = (await db.execute(select(User).where(User.id == app_obj.candidate_id))).scalar_one_or_none()
    if not cand_user:
        raise HTTPException(status_code=404, detail="Candidate account not found.")

    if mark_under_review and app_obj.status == "APPLIED":
        app_obj.status = "UNDER_REVIEW"
        await _notify_candidate_status_change(db, app_obj, job, "UNDER_REVIEW")
        await db.commit()
        await db.refresh(app_obj)

    notes = (
        await db.execute(
            select(RecruiterNote)
            .where(RecruiterNote.application_id == app_obj.id, RecruiterNote.recruiter_id == current_user.id)
            .order_by(RecruiterNote.created_at.desc())
        )
    ).scalars().all()
    return _serialize_applicant(app_obj, job, cand_user, notes=notes)


@router.patch("/applications/{application_id}/status")
async def update_application_status(
    application_id: int,
    payload: ApplicationStatusUpdate,
    current_user: User = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    app_obj, job = await _get_owned_application(db, application_id, current_user.id)
    new_status = payload.status.value
    prev_status = app_obj.status

    app_obj.status = new_status
    if payload.recruiter_feedback is not None:
        app_obj.recruiter_feedback = payload.recruiter_feedback
    if payload.reapplication_allowed is not None:
        app_obj.reapplication_allowed = payload.reapplication_allowed

    if new_status != prev_status:
        await _notify_candidate_status_change(db, app_obj, job, new_status)

    await db.commit()
    await db.refresh(app_obj)
    return {
        "id": app_obj.id,
        "status": app_obj.status,
        "recruiter_feedback": app_obj.recruiter_feedback,
        "reapplication_allowed": app_obj.reapplication_allowed,
    }


@router.post("/applications/bulk-shortlist")
async def bulk_shortlist_applicants(
    payload: BulkShortlistRequest,
    current_user: User = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    if not payload.application_ids:
        raise HTTPException(status_code=400, detail="No applications selected.")

    rows = (
        await db.execute(
            select(Application, JobDescription)
            .join(JobDescription, Application.job_id == JobDescription.id)
            .where(
                Application.id.in_(payload.application_ids),
                JobDescription.recruiter_id == current_user.id,
            )
        )
    ).all()

    if not rows:
        raise HTTPException(status_code=404, detail="No matching owned applications found.")

    updated_ids = []
    target_status = payload.status.value
    for app_obj, job in rows:
        prev = app_obj.status
        app_obj.status = target_status
        if payload.recruiter_feedback:
            app_obj.recruiter_feedback = payload.recruiter_feedback
        if prev != target_status:
            await _notify_candidate_status_change(db, app_obj, job, target_status)
        updated_ids.append(app_obj.id)

    await db.commit()
    return {"updated_count": len(updated_ids), "application_ids": updated_ids, "status": target_status}


@router.get("/applications/{application_id}/notes")
async def get_application_notes(
    application_id: int,
    current_user: User = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
) -> List[Dict[str, Any]]:
    await _get_owned_application(db, application_id, current_user.id)
    notes = (
        await db.execute(
            select(RecruiterNote)
            .where(RecruiterNote.application_id == application_id, RecruiterNote.recruiter_id == current_user.id)
            .order_by(RecruiterNote.created_at.desc())
        )
    ).scalars().all()
    return [{"id": n.id, "note": n.note, "created_at": n.created_at} for n in notes]


@router.post("/applications/{application_id}/notes", status_code=status.HTTP_201_CREATED)
async def add_application_note(
    application_id: int,
    payload: RecruiterNoteCreate,
    current_user: User = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    await _get_owned_application(db, application_id, current_user.id)
    note = RecruiterNote(
        application_id=application_id,
        recruiter_id=current_user.id,
        note=payload.note.strip(),
    )
    db.add(note)
    await db.commit()
    await db.refresh(note)
    return {"id": note.id, "note": note.note, "created_at": note.created_at}


@router.get("/applications/{application_id}/resume/preview")
async def recruiter_preview_applicant_resume(
    application_id: int,
    current_user: User = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
):
    """Strictly allow recruiter to preview only resumes submitted to their own job postings."""
    app_obj, _ = await _get_owned_application(db, application_id, current_user.id)
    return serve_stored_resume(app_obj.resume_file_path, app_obj.resume_file_name, inline=True)


@router.get("/applications/{application_id}/resume/preview-text")
async def recruiter_preview_applicant_resume_text(
    application_id: int,
    current_user: User = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
):
    app_obj, _ = await _get_owned_application(db, application_id, current_user.id)
    snap_parsed = (app_obj.resume_snapshot or {}).get("parsed_data") or {}
    return extract_resume_preview_text(app_obj.resume_file_path, snap_parsed)


@router.get("/applications/{application_id}/resume/download")
async def recruiter_download_applicant_resume(
    application_id: int,
    current_user: User = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
):
    """Strictly allow recruiter to download only resumes submitted to their own job postings."""
    app_obj, _ = await _get_owned_application(db, application_id, current_user.id)
    return serve_stored_resume(app_obj.resume_file_path, app_obj.resume_file_name, inline=False)


# ==============================================================================
# Recruiter Portal Interviews
# ==============================================================================

@router.get("/interviews")
async def list_recruiter_interviews(
    current_user: User = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
) -> List[Dict[str, Any]]:
    rows = (
        await db.execute(
            select(InterviewInvitation, JobDescription, User)
            .join(JobDescription, InterviewInvitation.job_description_id == JobDescription.id)
            .outerjoin(User, InterviewInvitation.candidate_user_id == User.id)
            .where(JobDescription.recruiter_id == current_user.id)
            .order_by(InterviewInvitation.created_at.desc())
        )
    ).all()

    return [
        {
            "id": inv.id,
            "application_id": inv.application_id,
            "job_description_id": inv.job_description_id,
            "job_title": job.title,
            "candidate_user_id": inv.candidate_user_id,
            "candidate_name": cand_user.full_name if cand_user else inv.email,
            "email": inv.email,
            "subject": inv.subject,
            "body": inv.body,
            "interview_type": inv.interview_type,
            "status": inv.status,
            "candidate_response": inv.candidate_response,
            "candidate_response_note": inv.candidate_response_note,
            "scheduled_at": inv.scheduled_at,
            "created_at": inv.created_at,
        }
        for inv, job, cand_user in rows
    ]


@router.post("/interviews", status_code=status.HTTP_201_CREATED)
async def schedule_applicant_interview(
    payload: PortalInterviewCreate,
    current_user: User = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    app_obj, job = await _get_owned_application(db, payload.application_id, current_user.id)
    cand_user = (await db.execute(select(User).where(User.id == app_obj.candidate_id))).scalar_one_or_none()
    if not cand_user:
        raise HTTPException(status_code=404, detail="Candidate account not found.")

    subject, body = orchestrator.generate_interview(
        candidate_name=cand_user.full_name,
        job_title=job.title,
        interview_type=payload.interview_type,
        scheduled_at=payload.scheduled_at,
        custom_notes=payload.custom_notes,
    )

    inv_status = "DRAFT"
    if payload.send_immediately:
        res = interview_agent.send_email(recipient_email=cand_user.email, subject=subject, body=body)
        if res.get("sent"):
            inv_status = "SENT"

    inv = InterviewInvitation(
        candidate_id=None,
        job_description_id=job.id,
        application_id=app_obj.id,
        recruiter_id=current_user.id,
        candidate_user_id=cand_user.id,
        email=cand_user.email,
        subject=subject,
        body=body,
        interview_type=payload.interview_type.value,
        status=inv_status,
        candidate_response="PENDING",
        scheduled_at=payload.scheduled_at,
    )
    db.add(inv)
    app_obj.status = "INTERVIEW_SCHEDULED"

    await create_notification(
        db=db,
        user_id=cand_user.id,
        role="candidate",
        title="Interview Scheduled",
        message=f"You have been invited to a {payload.interview_type.value} interview for '{job.title}'.",
        notif_type="success",
        related_entity_type="application",
        related_entity_id=app_obj.id,
    )

    await db.commit()
    await db.refresh(inv)
    return {
        "id": inv.id,
        "application_id": inv.application_id,
        "job_description_id": inv.job_description_id,
        "job_title": job.title,
        "candidate_user_id": inv.candidate_user_id,
        "candidate_name": cand_user.full_name,
        "email": inv.email,
        "subject": inv.subject,
        "body": inv.body,
        "interview_type": inv.interview_type,
        "status": inv.status,
        "candidate_response": inv.candidate_response,
        "scheduled_at": inv.scheduled_at,
        "created_at": inv.created_at,
    }


@router.post("/interviews/{interview_id}/send")
async def send_recruiter_interview(
    interview_id: int,
    current_user: User = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
):
    row = (
        await db.execute(
            select(InterviewInvitation, JobDescription)
            .join(JobDescription, InterviewInvitation.job_description_id == JobDescription.id)
            .where(InterviewInvitation.id == interview_id, JobDescription.recruiter_id == current_user.id)
        )
    ).first()
    if not row:
        raise HTTPException(status_code=404, detail="Interview invitation not found.")
    inv, _ = row
    result = interview_agent.send_email(recipient_email=inv.email, subject=inv.subject, body=inv.body)
    if result.get("sent"):
        inv.status = "SENT"
        await db.commit()
        await db.refresh(inv)
    return {"interview_id": inv.id, "status": inv.status, "email": inv.email, **result}


@router.put("/interviews/{interview_id}")
async def update_recruiter_interview(
    interview_id: int,
    payload: InterviewUpdate,
    current_user: User = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
):
    row = (
        await db.execute(
            select(InterviewInvitation, JobDescription)
            .join(JobDescription, InterviewInvitation.job_description_id == JobDescription.id)
            .where(InterviewInvitation.id == interview_id, JobDescription.recruiter_id == current_user.id)
        )
    ).first()
    if not row:
        raise HTTPException(status_code=404, detail="Interview invitation not found.")
    inv, _ = row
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
    return {"id": inv.id, "status": inv.status, "scheduled_at": inv.scheduled_at}


@router.delete("/interviews/{interview_id}")
async def delete_recruiter_interview(
    interview_id: int,
    current_user: User = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
):
    row = (
        await db.execute(
            select(InterviewInvitation, JobDescription)
            .join(JobDescription, InterviewInvitation.job_description_id == JobDescription.id)
            .where(InterviewInvitation.id == interview_id, JobDescription.recruiter_id == current_user.id)
        )
    ).first()
    if not row:
        raise HTTPException(status_code=404, detail="Interview invitation not found.")
    inv, _ = row
    await db.delete(inv)
    await db.commit()
    return {"message": f"Interview #{interview_id} deleted."}
