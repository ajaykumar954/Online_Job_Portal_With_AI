import mimetypes
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import HTTPException
from fastapi.responses import FileResponse

from src.agents.matching_agent import matching_agent
from src.agents.orchestrator import orchestrator
from src.models.schemas import (
    CandidateProfile,
    Certification,
    ContactInfo,
    Education,
    ExperienceLevel,
    StructuredJobDescription,
    WorkExperience,
)
from src.utils.file_utils import extract_text_from_file


def _coerce_list(val: Any) -> List[Any]:
    if isinstance(val, list):
        return val
    if isinstance(val, dict):
        items: List[Any] = []
        for k in ("technical", "tools", "languages", "domain", "soft"):
            if isinstance(val.get(k), list):
                items.extend(val[k])
        return items
    return []


def _parse_salary_number(salary_str: Optional[str]) -> float:
    """Extract lowest numeric salary value (normalized roughly to annual dollars) for filtering/sorting."""
    if not salary_str:
        return 0.0
    matches = re.findall(r"(\d[\d,]*)(?:\s*k)?", salary_str, flags=re.IGNORECASE)
    if not matches:
        return 0.0
    raw_num = matches[0].replace(",", "")
    try:
        val = float(raw_num)
        if re.search(r"\d\s*k\b", salary_str, flags=re.IGNORECASE) and val < 1000:
            val *= 1000.0
        return val
    except ValueError:
        return 0.0


def build_job_struct(job: Any) -> StructuredJobDescription:
    """Reconstruct StructuredJobDescription from DB row safely."""
    if job.structured_data:
        try:
            return StructuredJobDescription.model_validate(job.structured_data)
        except Exception:
            pass
    return orchestrator.process_job(job.title, job.description)


def serialize_job_card(
    job: Any,
    company: Optional[Any] = None,
    saved_job_ids: Optional[set] = None,
    application_map: Optional[Dict[int, Any]] = None,
    match_info: Optional[Dict[str, Any]] = None,
    applicants_count: Optional[int] = None,
) -> Dict[str, Any]:
    """Serialize JobDescription row into unified Job Card payload."""
    struct = job.structured_data or {}
    reqs = struct.get("requirements") or {}
    req_skills = _coerce_list(reqs.get("required_skills"))
    pref_skills = _coerce_list(reqs.get("preferred_skills"))
    responsibilities = reqs.get("responsibilities") or struct.get("responsibilities") or []

    comp_name = (
        (company.name if company else None)
        or job.company_name
        or "RecruitIQ Partner"
    )
    location = job.location or reqs.get("location") or struct.get("location") or "Remote / Flexible"
    salary_range = job.salary_range or reqs.get("salary_range") or struct.get("salary_range")
    employment_type = job.employment_type or reqs.get("employment_type") or struct.get("employment_type") or "Full-time"
    work_mode = job.work_mode or reqs.get("remote_work") or "On-site"
    if isinstance(work_mode, bool):
        work_mode = "Remote" if work_mode else "On-site"
    exp_level = job.experience_level or reqs.get("experience_level") or "MID"
    min_exp = reqs.get("min_experience_years", 0.0)

    app_obj = application_map.get(job.id) if application_map else None

    payload = {
        "id": job.id,
        "title": job.title,
        "description": job.description,
        "summary": struct.get("summary") or job.description[:220],
        "company_id": job.company_id,
        "company_name": comp_name,
        "company_logo": company.logo_url if company else None,
        "company_website": company.website if company else None,
        "company_industry": company.industry if company else None,
        "company_description": company.description if company else None,
        "company_location": company.location if company else None,
        "recruiter_id": job.recruiter_id,
        "location": location,
        "salary_range": salary_range,
        "salary_numeric": _parse_salary_number(salary_range),
        "employment_type": employment_type,
        "work_mode": work_mode,
        "experience_level": str(exp_level),
        "min_experience_years": min_exp,
        "education_required": reqs.get("education_required"),
        "required_skills": req_skills,
        "preferred_skills": pref_skills,
        "responsibilities": responsibilities,
        "status": getattr(job, "status", "ACTIVE") or "ACTIVE",
        "created_at": job.created_at,
        "updated_at": job.updated_at,
        "is_saved": bool(saved_job_ids and job.id in saved_job_ids),
        "has_applied": bool(app_obj and app_obj.status != "WITHDRAWN"),
        "application_id": app_obj.id if app_obj else None,
        "application_status": app_obj.status if app_obj else None,
        "reapplication_allowed": bool(app_obj.reapplication_allowed) if app_obj else False,
    }
    if match_info is not None:
        payload["match"] = match_info
    if applicants_count is not None:
        payload["applicants_count"] = applicants_count
    return payload


def build_candidate_profile_for_matching(
    user: Any,
    cand_profile: Optional[Any] = None,
    resume_parsed: Optional[Dict[str, Any]] = None,
) -> CandidateProfile:
    """Combine user profile and resume parsed data into CandidateProfile for matching_agent."""
    parsed = resume_parsed or {}

    profile_skills = _coerce_list(cand_profile.skills if cand_profile else [])
    resume_skills = _coerce_list(parsed.get("skills"))
    merged_skills = list(dict.fromkeys([str(s) for s in (profile_skills + resume_skills) if s]))

    raw_edu = (cand_profile.education if cand_profile and cand_profile.education else None) or parsed.get("education") or []
    educations = []
    for e in raw_edu:
        if isinstance(e, dict):
            educations.append(Education(degree=e.get("degree"), institution=e.get("institution"), year=e.get("year")))

    raw_exp = (cand_profile.work_experience if cand_profile and cand_profile.work_experience else None) or parsed.get("work_experience") or []
    work_exps = []
    for w in raw_exp:
        if isinstance(w, dict):
            work_exps.append(
                WorkExperience(
                    title=w.get("title") or w.get("job_title"),
                    company=w.get("company"),
                    duration=w.get("duration"),
                    years=float(w.get("years") or 0.0),
                    description=w.get("description"),
                )
            )

    total_years = 0.0
    if cand_profile and cand_profile.total_experience_years:
        total_years = float(cand_profile.total_experience_years)
    elif parsed.get("total_experience_years"):
        total_years = float(parsed["total_experience_years"])

    exp_level_raw = (cand_profile.experience_level if cand_profile else None) or parsed.get("experience_level") or "FRESHER"
    try:
        exp_level = ExperienceLevel(str(exp_level_raw).upper())
    except Exception:
        exp_level = ExperienceLevel.FRESHER

    summary_parts = [
        cand_profile.preferred_role if cand_profile and cand_profile.preferred_role else "",
        cand_profile.preferred_location if cand_profile and cand_profile.preferred_location else "",
        (cand_profile.summary if cand_profile and cand_profile.summary else "") or parsed.get("summary") or "",
        parsed.get("raw_text") or "",
    ]
    combined_summary = " ".join(p for p in summary_parts if p).strip()

    return CandidateProfile(
        id=user.id,
        name=user.full_name,
        contact_info=ContactInfo(
            name=user.full_name,
            email=user.email,
            phone=(cand_profile.phone if cand_profile else None) or (parsed.get("contact_info") or {}).get("phone"),
            location=(cand_profile.location if cand_profile else None),
        ),
        skills=merged_skills,
        work_experience=work_exps,
        total_experience_years=total_years,
        experience_level=exp_level,
        education=educations,
        certifications=[],
        projects=list((cand_profile.projects if cand_profile and cand_profile.projects else None) or parsed.get("projects") or []),
        summary=combined_summary[:2500] if combined_summary else None,
    )


def compute_portal_job_match(
    job: Any,
    user: Any,
    cand_profile: Optional[Any] = None,
    resume_parsed: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Run explainable AI matching between candidate and job, adding role/location preference context."""
    job_struct = build_job_struct(job)
    cand_schema = build_candidate_profile_for_matching(user, cand_profile, resume_parsed)
    match_res = matching_agent.match(job=job_struct, candidate=cand_schema, job_id=job.id, candidate_id=user.id)

    score = float(match_res.total_score)
    pref_notes: List[str] = []

    if cand_profile and cand_profile.preferred_role:
        pref_role_tokens = [t for t in cand_profile.preferred_role.lower().split() if len(t) > 2]
        if pref_role_tokens and any(t in job.title.lower() for t in pref_role_tokens):
            score = min(100.0, round(score + 3.0, 2))
            pref_notes.append(f"Matches preferred role ({cand_profile.preferred_role})")

    job_loc = (job.location or "").lower()
    job_mode = (job.work_mode or "").lower()
    if cand_profile and cand_profile.preferred_location:
        pref_loc = cand_profile.preferred_location.lower().strip()
        if pref_loc and (pref_loc in job_loc or "remote" in job_mode):
            score = min(100.0, round(score + 2.0, 2))
            pref_notes.append(
                "Remote-friendly role" if "remote" in job_mode else f"Matches preferred location ({cand_profile.preferred_location})"
            )

    explanation = match_res.explanation
    if pref_notes:
        explanation = f"{explanation} Preference fit: {'; '.join(pref_notes)}."

    return {
        "match_percentage": round(score, 1),
        "matched_skills": match_res.matched_skills,
        "missing_skills": match_res.missing_skills,
        "explanation": explanation,
        "recommendations": match_res.recommendations,
        "score_breakdown": match_res.score_breakdown.model_dump(),
        "preference_fit": pref_notes,
    }


def serve_stored_resume(file_path: str, file_name: str, inline: bool = False) -> FileResponse:
    """Safely serve a stored PDF or DOCX resume file for inline preview or download."""
    path = Path(file_path)
    if not path.exists() or not path.is_file():
        raise HTTPException(status_code=404, detail="Resume file not found on storage.")

    media_type, _ = mimetypes.guess_type(file_name)
    if path.suffix.lower() == ".pdf":
        media_type = "application/pdf"
    elif path.suffix.lower() == ".docx":
        media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    elif not media_type:
        media_type = "application/octet-stream"

    disposition = "inline" if inline else "attachment"
    safe_name = file_name.replace('"', "")
    return FileResponse(
        path=str(path),
        media_type=media_type,
        headers={"Content-Disposition": f'{disposition}; filename="{safe_name}"'},
    )


def extract_resume_preview_text(file_path: str, parsed_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Return extracted plain text preview for PDF/DOCX resumes."""
    path = Path(file_path)
    text = ""
    if path.exists() and path.is_file():
        try:
            text = extract_text_from_file(str(path))
        except Exception:
            text = (parsed_data or {}).get("raw_text", "")
    elif parsed_data:
        text = parsed_data.get("raw_text", "")

    return {
        "file_type": path.suffix.lower().lstrip("."),
        "text": text,
    }
