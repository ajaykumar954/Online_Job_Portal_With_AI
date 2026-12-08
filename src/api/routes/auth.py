import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.security import HTTPAuthorizationCredentials
from loguru import logger
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from src.database.database import get_db
from src.database.models import (
    CandidateUserProfile,
    Company,
    RecruiterProfile,
    RevokedToken,
    User,
)
from src.models.schemas import (
    AccountSettingsUpdate,
    AuthResponse,
    CandidateRegisterRequest,
    CompanyOut,
    ForgotPasswordRequest,
    LoginRequest,
    RecruiterRegisterRequest,
    ResetPasswordRequest,
    UserOut,
)
from src.utils.security import (
    _extract_token,
    bearer_scheme,
    create_access_token,
    decode_access_token,
    get_current_user,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _build_auth_response(user: User, company: Optional[Company] = None) -> AuthResponse:
    token = create_access_token(user_id=user.id, email=user.email, role=user.role)
    return AuthResponse(
        access_token=token,
        token_type="bearer",
        user=UserOut.model_validate(user),
        company=CompanyOut.model_validate(company) if company else None,
    )


@router.post("/candidate/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register_candidate(payload: CandidateRegisterRequest, db: AsyncSession = Depends(get_db)):
    """Register a new Job Seeker account and initialize CandidateProfile."""
    email_norm = payload.email.strip().lower()
    existing = (await db.execute(select(User).where(User.email == email_norm))).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    user = User(
        email=email_norm,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        role="candidate",
        is_active=True,
    )
    db.add(user)
    await db.flush()

    profile = CandidateUserProfile(
        user_id=user.id,
        phone=payload.phone,
        location=payload.location,
        preferred_role=payload.preferred_role,
        preferred_location=payload.preferred_location or payload.location,
    )
    db.add(profile)
    await db.commit()
    await db.refresh(user)

    logger.info(f"Registered Job Seeker #{user.id} ({user.email})")
    return _build_auth_response(user)


@router.post("/candidate/login", response_model=AuthResponse)
async def login_candidate(payload: LoginRequest, db: AsyncSession = Depends(get_db)):
    """Authenticate a Job Seeker and reject non-candidate accounts."""
    email_norm = payload.email.strip().lower()
    user = (await db.execute(select(User).where(User.email == email_norm))).scalar_one_or_none()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    if user.role != "candidate":
        raise HTTPException(
            status_code=403,
            detail="This account is registered as a Recruiter. Please use the Recruiter login portal.",
        )
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is disabled.")

    logger.info(f"Job Seeker #{user.id} logged in.")
    return _build_auth_response(user)


@router.post("/recruiter/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register_recruiter(payload: RecruiterRegisterRequest, db: AsyncSession = Depends(get_db)):
    """Register a new Recruiter account along with Company and RecruiterProfile."""
    email_norm = payload.email.strip().lower()
    existing = (await db.execute(select(User).where(User.email == email_norm))).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    user = User(
        email=email_norm,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        role="recruiter",
        is_active=True,
    )
    db.add(user)
    await db.flush()

    company = Company(
        owner_recruiter_id=user.id,
        name=payload.company_name.strip(),
        website=payload.company_website,
        industry=payload.company_industry,
        description=payload.company_description,
        location=payload.company_location,
    )
    db.add(company)
    await db.flush()

    rec_profile = RecruiterProfile(
        user_id=user.id,
        company_id=company.id,
        job_title=payload.job_title,
        phone=payload.phone,
    )
    db.add(rec_profile)
    await db.commit()
    await db.refresh(user)
    await db.refresh(company)

    logger.info(f"Registered Recruiter #{user.id} ({user.email}) for company '{company.name}'")
    return _build_auth_response(user, company=company)


@router.post("/recruiter/login", response_model=AuthResponse)
async def login_recruiter(payload: LoginRequest, db: AsyncSession = Depends(get_db)):
    """Authenticate a Recruiter and reject candidate accounts."""
    email_norm = payload.email.strip().lower()
    user = (await db.execute(select(User).where(User.email == email_norm))).scalar_one_or_none()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    if user.role != "recruiter":
        raise HTTPException(
            status_code=403,
            detail="This account is registered as a Job Seeker. Please use the Job Seeker login portal.",
        )
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is disabled.")

    rec_prof = (await db.execute(select(RecruiterProfile).where(RecruiterProfile.user_id == user.id))).scalar_one_or_none()
    company = None
    if rec_prof and rec_prof.company_id:
        company = (await db.execute(select(Company).where(Company.id == rec_prof.company_id))).scalar_one_or_none()
    if not company:
        company = (await db.execute(select(Company).where(Company.owner_recruiter_id == user.id))).scalar_one_or_none()

    logger.info(f"Recruiter #{user.id} logged in.")
    return _build_auth_response(user, company=company)


@router.post("/forgot-password")
async def forgot_password(payload: ForgotPasswordRequest, db: AsyncSession = Depends(get_db)):
    """Generate a time-limited password reset token."""
    email_norm = payload.email.strip().lower()
    user = (await db.execute(select(User).where(User.email == email_norm))).scalar_one_or_none()

    response: Dict[str, Any] = {
        "message": "If an account with that email exists, a password reset code has been generated."
    }
    if user:
        token = secrets.token_urlsafe(12)
        user.reset_token = hash_password(token)
        user.reset_token_expires_at = datetime.now(timezone.utc) + timedelta(minutes=30)
        await db.commit()
        logger.info(f"Generated password reset token for user #{user.id}")
        # In local/non-SMTP setups, surface the one-time reset code only when SMTP is disabled
        if not settings.SMTP_ENABLED:
            response["reset_token"] = token
    return response


@router.post("/reset-password")
async def reset_password(payload: ResetPasswordRequest, db: AsyncSession = Depends(get_db)):
    """Reset user password using a valid non-expired reset token."""
    email_norm = payload.email.strip().lower()
    user = (await db.execute(select(User).where(User.email == email_norm))).scalar_one_or_none()
    if not user or not user.reset_token or not user.reset_token_expires_at:
        raise HTTPException(status_code=400, detail="Invalid or expired password reset request.")

    expires_at = user.reset_token_expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if datetime.now(timezone.utc) > expires_at:
        raise HTTPException(status_code=400, detail="Password reset token has expired.")

    if not verify_password(payload.reset_token, user.reset_token):
        raise HTTPException(status_code=400, detail="Invalid password reset token.")

    user.password_hash = hash_password(payload.new_password)
    user.reset_token = None
    user.reset_token_expires_at = None
    await db.commit()
    logger.info(f"Password reset completed for user #{user.id}")
    return {"message": "Password reset successfully. You may now log in with your new password."}


@router.post("/logout")
async def logout(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    token: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Invalidate current JWT session by recording its jti."""
    raw_token = _extract_token(credentials, token)
    if raw_token:
        payload = decode_access_token(raw_token)
        jti = payload.get("jti")
        exp = payload.get("exp")
        if jti:
            existing = (await db.execute(select(RevokedToken).where(RevokedToken.jti == jti))).scalar_one_or_none()
            if not existing:
                exp_dt = datetime.fromtimestamp(int(exp), tz=timezone.utc) if exp else None
                db.add(RevokedToken(jti=jti, expires_at=exp_dt))
                await db.commit()
    return {"message": "Logged out successfully."}


@router.get("/me")
async def get_me(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Return authenticated user identity and role profile metadata."""
    data: Dict[str, Any] = {"user": UserOut.model_validate(current_user)}
    if current_user.role == "recruiter":
        rec_prof = (await db.execute(select(RecruiterProfile).where(RecruiterProfile.user_id == current_user.id))).scalar_one_or_none()
        company = None
        if rec_prof and rec_prof.company_id:
            company = (await db.execute(select(Company).where(Company.id == rec_prof.company_id))).scalar_one_or_none()
        data["company"] = CompanyOut.model_validate(company) if company else None
        data["job_title"] = rec_prof.job_title if rec_prof else None
    return data


@router.put("/settings")
async def update_account_settings(
    payload: AccountSettingsUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update account full name and/or change password."""
    if payload.full_name and payload.full_name.strip():
        current_user.full_name = payload.full_name.strip()

    if payload.new_password:
        if not payload.current_password or not verify_password(payload.current_password, current_user.password_hash):
            raise HTTPException(status_code=400, detail="Current password is incorrect.")
        current_user.password_hash = hash_password(payload.new_password)

    await db.commit()
    await db.refresh(current_user)
    return {"message": "Account settings updated successfully.", "user": UserOut.model_validate(current_user)}
