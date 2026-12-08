from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from loguru import logger
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from src.agents.orchestrator import orchestrator
from src.database.database import get_db
from src.database.models import (
    Application,
    CandidateUserProfile,
    Company,
    InterviewInvitation,
    JobDescription,
    Resume,
    SavedJob,
    User,
)
from src.models.schemas import (
    ApplicationCreate,
    CandidateProfileOut,
    CandidateProfileUpdate,
    InterviewRespondRequest,
    ResumeOut,
    ResumeParsedUpdate,
)
from src.utils.file_utils import save_uploaded_file
from src.utils.portal_helpers import (
    compute_portal_job_match,
    extract_resume_preview_text,
    serialize_job_card,
    serve_stored_resume,
)
from src.utils.security import (
    calculate_profile_completion,
    create_notification,
    require_candidate,
)

router = APIRouter(prefix="/candidate", tags=["Job Seeker Portal"])
ALLOWED_RESUME_EXTENSIONS = {".pdf", ".docx"}


async def _get_or_create_candidate_profile(db: AsyncSession, user: User) -> CandidateUserProfile:
    prof = (
        await db.execute(select(CandidateUserProfile).where(CandidateUserProfile.user_id == user.id))
    ).scalar_one_or_none()
    if not prof:
        prof = CandidateUserProfile(user_id=user.id)
        db.add(prof)
        await db.commit()
        await db.refresh(prof)
    return prof


def _validate_resume_filename(filename: Optional[str]) -> None:
    ext = Path(filename or "").suffix.lower()
    if ext not in ALLOWED_RESUME_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only PDF (.pdf) and Word (.docx) resumes are supported.",
        )


def _parsed_profile_to_dict(parsed: Any) -> Dict[str, Any]:
    data = parsed.model_dump()
    if data.get("experience_level") and hasattr(data["experience_level"], "value"):
        data["experience_level"] = data["experience_level"].value
    return data


async def _sync_resume_to_profile_if_empty(
    db: AsyncSession,
    user: User,
    prof: CandidateUserProfile,
    parsed_dict: Dict[str, Any],
    force: bool = False,
) -> None:
    contact = parsed_dict.get("contact_info") or {}
    if (force or not prof.phone) and contact.get("phone"):
        prof.phone = contact.get("phone")
    if (force or not prof.summary) and parsed_dict.get("summary"):
        prof.summary = parsed_dict.get("summary")
    if (force or not prof.skills) and parsed_dict.get("skills"):
        prof.skills = list(parsed_dict.get("skills") or [])
    if (force or not prof.education) and parsed_dict.get("education"):
        prof.education = list(parsed_dict.get("education") or [])
    if (force or not prof.work_experience) and parsed_dict.get("work_experience"):
        prof.work_experience = list(parsed_dict.get("work_experience") or [])
    if (force or not prof.projects) and parsed_dict.get("projects"):
        prof.projects = list(parsed_dict.get("projects") or [])
    if (force or not prof.certifications) and parsed_dict.get("certifications"):
        prof.certifications = list(parsed_dict.get("certifications") or [])
    if (force or not prof.total_experience_years) and parsed_dict.get("total_experience_years"):
        prof.total_experience_years = float(parsed_dict.get("total_experience_years") or 0.0)
    if parsed_dict.get("experience_level") and (force or prof.experience_level == "FRESHER"):
        prof.experience_level = str(parsed_dict["experience_level"])
    await db.flush()


# ==============================================================================
# Dashboard
# ==============================================================================

@router.get("/dashboard")
async def get_candidate_dashboard(
    current_user: User = Depends(require_candidate),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Return personalized Job Seeker analytics, status breakdown, recent jobs, and top AI recommendations."""
    prof = await _get_or_create_candidate_profile(db, current_user)
    resumes = (
        await db.execute(
            select(Resume)
            .where(Resume.user_id == current_user.id)
            .order_by(Resume.is_primary.desc(), Resume.created_at.desc())
        )
    ).scalars().all()
    primary_resume = resumes[0] if resumes else None

    active_job_rows = (
        await db.execute(
            select(JobDescription, Company)
            .outerjoin(Company, JobDescription.company_id == Company.id)
            .where(JobDescription.status == "ACTIVE")
            .order_by(JobDescription.created_at.desc())
        )
    ).all()

    apps = (
        await db.execute(select(Application).where(Application.candidate_id == current_user.id))
    ).scalars().all()
    saved_ids = set(
        (await db.execute(select(SavedJob.job_id).where(SavedJob.user_id == current_user.id))).scalars().all()
    )
    app_map = {a.job_id: a for a in apps}

    status_counts = {
        "APPLIED": 0,
        "UNDER_REVIEW": 0,
        "SHORTLISTED": 0,
        "INTERVIEW_SCHEDULED": 0,
        "SELECTED": 0,
        "REJECTED": 0,
        "WITHDRAWN": 0,
    }
    for app in apps:
        key = app.status if app.status in status_counts else "APPLIED"
        status_counts[key] += 1

    active_apps_count = sum(v for k, v in status_counts.items() if k != "WITHDRAWN")

    recommended_cards: List[Dict[str, Any]] = []
    recent_cards: List[Dict[str, Any]] = []
    resume_parsed = primary_resume.parsed_data if primary_resume else None

    for idx, (job, company) in enumerate(active_job_rows):
        match_info = compute_portal_job_match(
            job=job,
            user=current_user,
            cand_profile=prof,
            resume_parsed=resume_parsed,
        )
        card = serialize_job_card(
            job=job,
            company=company,
            saved_job_ids=saved_ids,
            application_map=app_map,
            match_info=match_info,
        )
        if idx < 5:
            recent_cards.append(card)
        recommended_cards.append(card)

    recommended_cards.sort(key=lambda c: (c.get("match") or {}).get("match_percentage", 0.0), reverse=True)
    top_recommended = [c for c in recommended_cards if (c.get("match") or {}).get("match_percentage", 0.0) >= 35.0][:5]
    if not top_recommended:
        top_recommended = recommended_cards[:5]

    completion = calculate_profile_completion(current_user, prof, has_resume=bool(resumes))

    return {
        "candidate_name": current_user.full_name,
        "total_jobs_available": len(active_job_rows),
        "recommended_jobs_count": len(top_recommended),
        "applied_jobs_count": active_apps_count,
        "shortlisted_count": status_counts["SHORTLISTED"],
        "rejected_count": status_counts["REJECTED"],
        "under_review_count": status_counts["UNDER_REVIEW"],
        "interview_scheduled_count": status_counts["INTERVIEW_SCHEDULED"],
        "selected_count": status_counts["SELECTED"],
        "saved_jobs_count": len(saved_ids),
        "resumes_count": len(resumes),
        "profile_completion": completion,
        "status_breakdown": status_counts,
        "recent_jobs": recent_cards,
        "recommended_jobs": top_recommended,
    }


# ==============================================================================
# Profile
# ==============================================================================

@router.get("/profile", response_model=CandidateProfileOut)
async def get_candidate_profile(
    current_user: User = Depends(require_candidate),
    db: AsyncSession = Depends(get_db),
):
    prof = await _get_or_create_candidate_profile(db, current_user)
    has_resume = bool(
        (await db.execute(select(Resume.id).where(Resume.user_id == current_user.id))).first()
    )
    return CandidateProfileOut(
        user_id=current_user.id,
        full_name=current_user.full_name,
        email=current_user.email,
        headline=prof.headline,
        phone=prof.phone,
        location=prof.location,
        preferred_role=prof.preferred_role,
        preferred_location=prof.preferred_location,
        skills=prof.skills or [],
        education=prof.education or [],
        work_experience=prof.work_experience or [],
        projects=prof.projects or [],
        certifications=prof.certifications or [],
        total_experience_years=prof.total_experience_years or 0.0,
        experience_level=prof.experience_level or "FRESHER",
        summary=prof.summary,
        linkedin_url=prof.linkedin_url,
        github_url=prof.github_url,
        portfolio_url=prof.portfolio_url,
        profile_completion=calculate_profile_completion(current_user, prof, has_resume=has_resume),
    )


@router.put("/profile", response_model=CandidateProfileOut)
async def update_candidate_profile(
    payload: CandidateProfileUpdate,
    current_user: User = Depends(require_candidate),
    db: AsyncSession = Depends(get_db),
):
    prof = await _get_or_create_candidate_profile(db, current_user)
    if payload.full_name and payload.full_name.strip():
        current_user.full_name = payload.full_name.strip()

    update_fields = payload.model_dump(exclude_unset=True, exclude={"full_name"})
    for field, value in update_fields.items():
        if hasattr(prof, field):
            setattr(prof, field, value)

    await db.commit()
    await db.refresh(current_user)
    await db.refresh(prof)
    return await get_candidate_profile(current_user=current_user, db=db)


# ==============================================================================
# AI Job Recommendations & Saved Jobs
# ==============================================================================

@router.get("/recommendations")
async def get_job_recommendations(
    current_user: User = Depends(require_candidate),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    prof = await _get_or_create_candidate_profile(db, current_user)
    primary_resume = (
        await db.execute(
            select(Resume)
            .where(Resume.user_id == current_user.id)
            .order_by(Resume.is_primary.desc(), Resume.created_at.desc())
        )
    ).scalars().first()
    rows = (
        await db.execute(
            select(JobDescription, Company)
            .outerjoin(Company, JobDescription.company_id == Company.id)
            .where(JobDescription.status == "ACTIVE")
        )
    ).all()

    saved_ids = set(
        (await db.execute(select(SavedJob.job_id).where(SavedJob.user_id == current_user.id))).scalars().all()
    )
    apps = (
        await db.execute(select(Application).where(Application.candidate_id == current_user.id))
    ).scalars().all()
    app_map = {a.job_id: a for a in apps}

    recommendations = []
    resume_parsed = primary_resume.parsed_data if primary_resume else None
    for job, company in rows:
        match_info = compute_portal_job_match(
            job=job,
            user=current_user,
            cand_profile=prof,
            resume_parsed=resume_parsed,
        )
        recommendations.append(
            serialize_job_card(
                job=job,
                company=company,
                saved_job_ids=saved_ids,
                application_map=app_map,
                match_info=match_info,
            )
        )

    recommendations.sort(key=lambda r: (r.get("match") or {}).get("match_percentage", 0.0), reverse=True)
    return {"total": len(recommendations), "recommendations": recommendations}


@router.get("/saved-jobs")
async def list_saved_jobs(
    current_user: User = Depends(require_candidate),
    db: AsyncSession = Depends(get_db),
) -> List[Dict[str, Any]]:
    rows = (
        await db.execute(
            select(SavedJob, JobDescription, Company)
            .join(JobDescription, SavedJob.job_id == JobDescription.id)
            .outerjoin(Company, JobDescription.company_id == Company.id)
            .where(SavedJob.user_id == current_user.id)
            .order_by(SavedJob.created_at.desc())
        )
    ).all()
    apps = (
        await db.execute(select(Application).where(Application.candidate_id == current_user.id))
    ).scalars().all()
    app_map = {a.job_id: a for a in apps}
    saved_ids = {sj.job_id for sj, _, _ in rows}
    return [serialize_job_card(job=j, company=c, saved_job_ids=saved_ids, application_map=app_map) for _, j, c in rows]


@router.post("/saved-jobs/{job_id}", status_code=status.HTTP_201_CREATED)
async def save_job(
    job_id: int,
    current_user: User = Depends(require_candidate),
    db: AsyncSession = Depends(get_db),
):
    job = (await db.execute(select(JobDescription).where(JobDescription.id == job_id))).scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail=f"Job #{job_id} not found.")

    existing = (
        await db.execute(select(SavedJob).where(SavedJob.user_id == current_user.id, SavedJob.job_id == job_id))
    ).scalar_one_or_none()
    if not existing:
        db.add(SavedJob(user_id=current_user.id, job_id=job_id))
        await db.commit()
    return {"message": "Job saved to bookmarks.", "job_id": job_id, "is_saved": True}


@router.delete("/saved-jobs/{job_id}")
async def unsave_job(
    job_id: int,
    current_user: User = Depends(require_candidate),
    db: AsyncSession = Depends(get_db),
):
    existing = (
        await db.execute(select(SavedJob).where(SavedJob.user_id == current_user.id, SavedJob.job_id == job_id))
    ).scalar_one_or_none()
    if existing:
        await db.delete(existing)
        await db.commit()
    return {"message": "Job removed from saved list.", "job_id": job_id, "is_saved": False}


# ==============================================================================
# Resume Upload & Management
# ==============================================================================

@router.post("/resumes", response_model=ResumeOut, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile = File(...),
    current_user: User = Depends(require_candidate),
    db: AsyncSession = Depends(get_db),
):
    """Upload PDF or DOCX resume, validate, store, and extract structured AI profile."""
    _validate_resume_filename(file.filename)
    orig_name, file_path, file_size = await save_uploaded_file(file, destination_dir=settings.CV_DIR)

    try:
        parsed_schema = orchestrator.process_cv(file_path=file_path, original_filename=orig_name)
        parsed_dict = _parsed_profile_to_dict(parsed_schema)
        proc_status = "COMPLETED"
    except Exception as exc:
        logger.error(f"Resume parsing error for user #{current_user.id} ('{orig_name}'): {exc}")
        parsed_dict = {
            "name": current_user.full_name,
            "contact_info": {"name": current_user.full_name, "email": current_user.email},
            "skills": [],
            "education": [],
            "work_experience": [],
            "projects": [],
            "certifications": [],
            "total_experience_years": 0.0,
            "summary": "",
        }
        proc_status = "FAILED"

    existing_count = len(
        (await db.execute(select(Resume.id).where(Resume.user_id == current_user.id))).scalars().all()
    )

    resume = Resume(
        user_id=current_user.id,
        file_name=orig_name,
        file_path=file_path,
        file_size=file_size,
        mime_type=file.content_type,
        is_primary=(existing_count == 0),
        parsed_data=parsed_dict,
        processing_status=proc_status,
    )
    db.add(resume)

    prof = await _get_or_create_candidate_profile(db, current_user)
    await _sync_resume_to_profile_if_empty(db, current_user, prof, parsed_dict, force=False)

    await db.commit()
    await db.refresh(resume)
    return resume


@router.get("/resumes", response_model=List[ResumeOut])
async def list_resumes(
    current_user: User = Depends(require_candidate),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.execute(
            select(Resume)
            .where(Resume.user_id == current_user.id)
            .order_by(Resume.is_primary.desc(), Resume.created_at.desc())
        )
    ).scalars().all()
    return rows


@router.put("/resumes/{resume_id}", response_model=ResumeOut)
async def update_resume_parsed_data(
    resume_id: int,
    payload: ResumeParsedUpdate,
    current_user: User = Depends(require_candidate),
    db: AsyncSession = Depends(get_db),
):
    """Allow candidate to review and correct AI-extracted resume fields without mutating past application snapshots."""
    resume = (
        await db.execute(select(Resume).where(Resume.id == resume_id, Resume.user_id == current_user.id))
    ).scalar_one_or_none()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")

    parsed = dict(resume.parsed_data or {})
    contact = dict(parsed.get("contact_info") or {})

    if payload.name is not None:
        parsed["name"] = payload.name
        contact["name"] = payload.name
    if payload.email is not None:
        contact["email"] = payload.email
    if payload.phone is not None:
        contact["phone"] = payload.phone
    parsed["contact_info"] = contact

    for key in ("skills", "education", "work_experience", "projects", "certifications", "total_experience_years", "summary"):
        val = getattr(payload, key)
        if val is not None:
            parsed[key] = val

    resume.parsed_data = parsed
    if payload.sync_to_profile:
        prof = await _get_or_create_candidate_profile(db, current_user)
        await _sync_resume_to_profile_if_empty(db, current_user, prof, parsed, force=True)

    await db.commit()
    await db.refresh(resume)
    return resume


@router.post("/resumes/{resume_id}/set-primary", response_model=ResumeOut)
async def set_primary_resume(
    resume_id: int,
    current_user: User = Depends(require_candidate),
    db: AsyncSession = Depends(get_db),
):
    resumes = (
        await db.execute(select(Resume).where(Resume.user_id == current_user.id))
    ).scalars().all()
    target = None
    for r in resumes:
        if r.id == resume_id:
            r.is_primary = True
            target = r
        else:
            r.is_primary = False
    if not target:
        raise HTTPException(status_code=404, detail="Resume not found.")
    await db.commit()
    await db.refresh(target)
    return target


@router.put("/resumes/{resume_id}/replace", response_model=ResumeOut)
async def replace_resume_file(
    resume_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(require_candidate),
    db: AsyncSession = Depends(get_db),
):
    resume = (
        await db.execute(select(Resume).where(Resume.id == resume_id, Resume.user_id == current_user.id))
    ).scalar_one_or_none()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")

    _validate_resume_filename(file.filename)
    orig_name, file_path, file_size = await save_uploaded_file(file, destination_dir=settings.CV_DIR)

    try:
        parsed_schema = orchestrator.process_cv(file_path=file_path, original_filename=orig_name)
        parsed_dict = _parsed_profile_to_dict(parsed_schema)
        proc_status = "COMPLETED"
    except Exception:
        parsed_dict = resume.parsed_data or {}
        proc_status = "FAILED"

    resume.file_name = orig_name
    resume.file_path = file_path
    resume.file_size = file_size
    resume.mime_type = file.content_type
    resume.parsed_data = parsed_dict
    resume.processing_status = proc_status
    await db.commit()
    await db.refresh(resume)
    return resume


@router.delete("/resumes/{resume_id}")
async def delete_resume(
    resume_id: int,
    current_user: User = Depends(require_candidate),
    db: AsyncSession = Depends(get_db),
):
    resume = (
        await db.execute(select(Resume).where(Resume.id == resume_id, Resume.user_id == current_user.id))
    ).scalar_one_or_none()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")

    was_primary = resume.is_primary
    # Only delete the physical file if no past application snapshot references it
    linked_app = (
        await db.execute(select(Application.id).where(Application.resume_file_path == resume.file_path))
    ).first()
    file_path = Path(resume.file_path)

    await db.delete(resume)
    await db.flush()

    if not linked_app and file_path.exists():
        try:
            file_path.unlink()
        except Exception:
            pass

    if was_primary:
        next_resume = (
            await db.execute(
                select(Resume).where(Resume.user_id == current_user.id).order_by(Resume.created_at.desc())
            )
        ).scalars().first()
        if next_resume:
            next_resume.is_primary = True

    await db.commit()
    return {"message": "Resume deleted successfully.", "id": resume_id}


@router.get("/resumes/{resume_id}/preview")
async def preview_resume(
    resume_id: int,
    current_user: User = Depends(require_candidate),
    db: AsyncSession = Depends(get_db),
):
    resume = (
        await db.execute(select(Resume).where(Resume.id == resume_id, Resume.user_id == current_user.id))
    ).scalar_one_or_none()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    return serve_stored_resume(resume.file_path, resume.file_name, inline=True)


@router.get("/resumes/{resume_id}/preview-text")
async def preview_resume_text(
    resume_id: int,
    current_user: User = Depends(require_candidate),
    db: AsyncSession = Depends(get_db),
):
    resume = (
        await db.execute(select(Resume).where(Resume.id == resume_id, Resume.user_id == current_user.id))
    ).scalar_one_or_none()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    return extract_resume_preview_text(resume.file_path, resume.parsed_data)


@router.get("/resumes/{resume_id}/download")
async def download_resume(
    resume_id: int,
    current_user: User = Depends(require_candidate),
    db: AsyncSession = Depends(get_db),
):
    resume = (
        await db.execute(select(Resume).where(Resume.id == resume_id, Resume.user_id == current_user.id))
    ).scalar_one_or_none()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    return serve_stored_resume(resume.file_path, resume.file_name, inline=False)


# ==============================================================================
# Job Application Workflow & Tracking
# ==============================================================================

@router.post("/applications", status_code=status.HTTP_201_CREATED)
async def submit_application(
    payload: ApplicationCreate,
    current_user: User = Depends(require_candidate),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Submit a job application referencing candidate, job, recruiter, and an immutable resume snapshot."""
    job_row = (
        await db.execute(
            select(JobDescription, Company)
            .outerjoin(Company, JobDescription.company_id == Company.id)
            .where(JobDescription.id == payload.job_id)
        )
    ).first()
    if not job_row:
        raise HTTPException(status_code=404, detail=f"Job #{payload.job_id} not found.")
    job, company = job_row

    if getattr(job, "status", "ACTIVE") != "ACTIVE":
        raise HTTPException(status_code=400, detail="This job posting is closed and no longer accepting applications.")

    resume = (
        await db.execute(
            select(Resume).where(Resume.id == payload.resume_id, Resume.user_id == current_user.id)
        )
    ).scalar_one_or_none()
    if not resume:
        raise HTTPException(status_code=404, detail="Selected resume not found for your account.")

    existing_app = (
        await db.execute(
            select(Application).where(
                Application.candidate_id == current_user.id,
                Application.job_id == payload.job_id,
            )
        )
    ).scalar_one_or_none()

    if existing_app and existing_app.status != "WITHDRAWN" and not existing_app.reapplication_allowed:
        raise HTTPException(
            status_code=409,
            detail="You have already applied for this position.",
        )

    prof = await _get_or_create_candidate_profile(db, current_user)
    match_info = compute_portal_job_match(
        job=job,
        user=current_user,
        cand_profile=prof,
        resume_parsed=resume.parsed_data,
    )

    # Immutable snapshot at application time
    snapshot = {
        "resume_id": resume.id,
        "file_name": resume.file_name,
        "file_size": resume.file_size,
        "parsed_data": dict(resume.parsed_data or {}),
        "candidate_profile": {
            "full_name": current_user.full_name,
            "email": current_user.email,
            "phone": prof.phone,
            "location": prof.location,
            "headline": prof.headline,
            "skills": list(prof.skills or []),
            "total_experience_years": prof.total_experience_years or 0.0,
            "experience_level": prof.experience_level or "FRESHER",
            "education": list(prof.education or []),
            "work_experience": list(prof.work_experience or []),
            "projects": list(prof.projects or []),
            "certifications": list(prof.certifications or []),
            "summary": prof.summary,
        },
    }

    if existing_app:
        existing_app.recruiter_id = job.recruiter_id
        existing_app.resume_id = resume.id
        existing_app.resume_file_name = resume.file_name
        existing_app.resume_file_path = resume.file_path
        existing_app.resume_snapshot = snapshot
        existing_app.cover_letter = payload.cover_letter
        existing_app.ai_match_score = float(match_info["match_percentage"])
        existing_app.ai_match_details = match_info
        existing_app.status = "APPLIED"
        existing_app.reapplication_allowed = False
        app_obj = existing_app
    else:
        app_obj = Application(
            candidate_id=current_user.id,
            job_id=job.id,
            recruiter_id=job.recruiter_id,
            resume_id=resume.id,
            resume_file_name=resume.file_name,
            resume_file_path=resume.file_path,
            resume_snapshot=snapshot,
            cover_letter=payload.cover_letter,
            ai_match_score=float(match_info["match_percentage"]),
            ai_match_details=match_info,
            status="APPLIED",
            reapplication_allowed=False,
        )
        db.add(app_obj)

    await db.flush()

    comp_name = (company.name if company else None) or job.company_name or "RecruitIQ Partner"
    await create_notification(
        db=db,
        user_id=current_user.id,
        role="candidate",
        title="Application Submitted",
        message=f"Your application for '{job.title}' at {comp_name} was submitted successfully.",
        notif_type="success",
        related_entity_type="application",
        related_entity_id=app_obj.id,
    )
    if job.recruiter_id:
        await create_notification(
            db=db,
            user_id=job.recruiter_id,
            role="recruiter",
            title="New Candidate Application",
            message=f"{current_user.full_name} applied for '{job.title}' (AI Match: {match_info['match_percentage']}%).",
            notif_type="info",
            related_entity_type="application",
            related_entity_id=app_obj.id,
        )

    await db.commit()
    await db.refresh(app_obj)

    return {
        "message": "Application submitted successfully.",
        "application_id": app_obj.id,
        "status": app_obj.status,
        "ai_match_score": app_obj.ai_match_score,
        "job_title": job.title,
        "company_name": comp_name,
        "applied_at": app_obj.applied_at,
    }


async def _serialize_candidate_application(db: AsyncSession, app_obj: Application, job: JobDescription, company: Optional[Company]) -> Dict[str, Any]:
    interviews = (
        await db.execute(
            select(InterviewInvitation)
            .where(InterviewInvitation.application_id == app_obj.id)
            .order_by(InterviewInvitation.created_at.desc())
        )
    ).scalars().all()

    return {
        "id": app_obj.id,
        "job_id": job.id,
        "job_title": job.title,
        "company_name": (company.name if company else None) or job.company_name or "RecruitIQ Partner",
        "location": job.location or "Remote / Flexible",
        "employment_type": job.employment_type or "Full-time",
        "work_mode": job.work_mode or "On-site",
        "salary_range": job.salary_range,
        "resume_id": app_obj.resume_id,
        "resume_file_name": app_obj.resume_file_name,
        "resume_snapshot": app_obj.resume_snapshot,
        "cover_letter": app_obj.cover_letter,
        "ai_match_score": app_obj.ai_match_score,
        "ai_match_details": app_obj.ai_match_details,
        "status": app_obj.status,
        "recruiter_feedback": app_obj.recruiter_feedback,
        "applied_at": app_obj.applied_at,
        "updated_at": app_obj.updated_at,
        "interviews": [
            {
                "id": inv.id,
                "interview_type": inv.interview_type,
                "subject": inv.subject,
                "body": inv.body,
                "status": inv.status,
                "candidate_response": inv.candidate_response,
                "candidate_response_note": inv.candidate_response_note,
                "scheduled_at": inv.scheduled_at,
                "created_at": inv.created_at,
            }
            for inv in interviews
        ],
    }


@router.get("/applications")
async def list_my_applications(
    current_user: User = Depends(require_candidate),
    db: AsyncSession = Depends(get_db),
) -> List[Dict[str, Any]]:
    rows = (
        await db.execute(
            select(Application, JobDescription, Company)
            .join(JobDescription, Application.job_id == JobDescription.id)
            .outerjoin(Company, JobDescription.company_id == Company.id)
            .where(Application.candidate_id == current_user.id)
            .order_by(Application.applied_at.desc())
        )
    ).all()
    return [await _serialize_candidate_application(db, app_obj, job, comp) for app_obj, job, comp in rows]


@router.get("/applications/{application_id}")
async def get_my_application_detail(
    application_id: int,
    current_user: User = Depends(require_candidate),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    row = (
        await db.execute(
            select(Application, JobDescription, Company)
            .join(JobDescription, Application.job_id == JobDescription.id)
            .outerjoin(Company, JobDescription.company_id == Company.id)
            .where(Application.id == application_id, Application.candidate_id == current_user.id)
        )
    ).first()
    if not row:
        raise HTTPException(status_code=404, detail="Application not found.")
    app_obj, job, comp = row
    return await _serialize_candidate_application(db, app_obj, job, comp)


@router.get("/applications/{application_id}/resume/download")
async def download_submitted_resume(
    application_id: int,
    current_user: User = Depends(require_candidate),
    db: AsyncSession = Depends(get_db),
):
    app_obj = (
        await db.execute(
            select(Application).where(Application.id == application_id, Application.candidate_id == current_user.id)
        )
    ).scalar_one_or_none()
    if not app_obj:
        raise HTTPException(status_code=404, detail="Application not found.")
    return serve_stored_resume(app_obj.resume_file_path, app_obj.resume_file_name, inline=False)


@router.get("/applications/{application_id}/resume/preview")
async def preview_submitted_resume(
    application_id: int,
    current_user: User = Depends(require_candidate),
    db: AsyncSession = Depends(get_db),
):
    app_obj = (
        await db.execute(
            select(Application).where(Application.id == application_id, Application.candidate_id == current_user.id)
        )
    ).scalar_one_or_none()
    if not app_obj:
        raise HTTPException(status_code=404, detail="Application not found.")
    return serve_stored_resume(app_obj.resume_file_path, app_obj.resume_file_name, inline=True)


@router.get("/applications/{application_id}/resume/preview-text")
async def preview_submitted_resume_text(
    application_id: int,
    current_user: User = Depends(require_candidate),
    db: AsyncSession = Depends(get_db),
):
    app_obj = (
        await db.execute(
            select(Application).where(Application.id == application_id, Application.candidate_id == current_user.id)
        )
    ).scalar_one_or_none()
    if not app_obj:
        raise HTTPException(status_code=404, detail="Application not found.")
    snap_parsed = (app_obj.resume_snapshot or {}).get("parsed_data") or {}
    return extract_resume_preview_text(app_obj.resume_file_path, snap_parsed)


@router.post("/applications/{application_id}/withdraw")
async def withdraw_application(
    application_id: int,
    current_user: User = Depends(require_candidate),
    db: AsyncSession = Depends(get_db),
):
    app_obj = (
        await db.execute(
            select(Application).where(Application.id == application_id, Application.candidate_id == current_user.id)
        )
    ).scalar_one_or_none()
    if not app_obj:
        raise HTTPException(status_code=404, detail="Application not found.")

    if app_obj.status in {"SELECTED", "REJECTED"}:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot withdraw an application that has already been finalized ({app_obj.status}).",
        )
    if app_obj.status == "WITHDRAWN":
        raise HTTPException(status_code=400, detail="Application is already withdrawn.")

    app_obj.status = "WITHDRAWN"
    await db.commit()
    return {"message": "Application withdrawn successfully.", "status": app_obj.status}


@router.post("/interviews/{interview_id}/respond")
async def respond_to_interview_invitation(
    interview_id: int,
    payload: InterviewRespondRequest,
    current_user: User = Depends(require_candidate),
    db: AsyncSession = Depends(get_db),
):
    """Allow candidate to accept, decline, or request reschedule on an interview invitation and notify recruiter."""
    inv = (
        await db.execute(
            select(InterviewInvitation).where(
                InterviewInvitation.id == interview_id,
                InterviewInvitation.candidate_user_id == current_user.id,
            )
        )
    ).scalar_one_or_none()
    if not inv:
        raise HTTPException(status_code=404, detail="Interview invitation not found.")

    resp_upper = payload.response.strip().upper()
    if resp_upper not in {"ACCEPTED", "DECLINED", "RESCHEDULE_REQUESTED"}:
        raise HTTPException(status_code=400, detail="Invalid interview response option.")

    inv.candidate_response = resp_upper
    inv.candidate_response_note = payload.note

    if inv.recruiter_id:
        await create_notification(
            db=db,
            user_id=inv.recruiter_id,
            role="recruiter",
            title=f"Interview Response: {resp_upper}",
            message=f"{current_user.full_name} responded '{resp_upper}' to the {inv.interview_type} interview invitation.",
            notif_type="info",
            related_entity_type="interview",
            related_entity_id=inv.id,
        )

    await db.commit()
    return {"message": "Interview response submitted.", "candidate_response": inv.candidate_response}
