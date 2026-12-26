"""Authentication and user profile management endpoints."""
from datetime import datetime, timedelta, timezone
import secrets

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.database import get_db
from app.core.dependencies import get_current_user, record_audit
from app.core.rate_limit import login_throttler
from app.core.security import (
    create_access_token,
    create_refresh_token,
    create_reset_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models import DoctorProfile, Role, RoleName, User
from app.schemas.schemas import (
    DoctorProfileOut,
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    ProfileUpdateRequest,
    RefreshRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserOut,
    VerifyEmailRequest,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])
settings = get_settings()


def _serialize_user(user: User) -> UserOut:
    dp = None
    if user.doctor_profile:
        dp = DoctorProfileOut.model_validate(user.doctor_profile)
    return UserOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role.name if user.role else RoleName.DOCTOR.value,
        is_active=user.is_active,
        is_email_verified=user.is_email_verified,
        last_login_at=user.last_login_at,
        created_at=user.created_at,
        doctor_profile=dp,
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    doctor_role = db.query(Role).filter(Role.name == RoleName.DOCTOR.value).first()
    if not doctor_role:
        doctor_role = Role(name=RoleName.DOCTOR.value, description="Doctor role")
        db.add(doctor_role)
        db.flush()

    reg_no = payload.registration_number.strip() if payload.registration_number else None
    if reg_no:
        dup_reg = db.query(DoctorProfile).filter(DoctorProfile.registration_number == reg_no).first()
        if dup_reg:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This medical registration number is already registered.",
            )

    user = User(
        email=payload.email.lower(),
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        role_id=doctor_role.id,
        is_active=True,
        is_email_verified=False,
        verification_token=secrets.token_urlsafe(24),
        last_login_at=datetime.now(timezone.utc),
    )
    db.add(user)
    db.flush()

    profile = DoctorProfile(
        user_id=user.id,
        specialization=payload.specialization,
        registration_number=reg_no,
        department=payload.department,
        phone=payload.phone,
        hospital_name=payload.hospital_name,
        preferred_language=payload.preferred_language,
    )
    db.add(profile)
    db.flush()

    record_audit(db, user=user, action="user.register", resource_type="user", resource_id=user.id, request=request)
    db.commit()

    user = db.query(User).options(joinedload(User.role), joinedload(User.doctor_profile)).filter(User.id == user.id).first()
    access = create_access_token(user.id, user.role.name)
    refresh = create_refresh_token(user.id, user.role.name)
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=_serialize_user(user),
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    client_ip = request.client.host if request.client else "unknown"
    throttle_key = f"{client_ip}:{email}"

    blocked, retry_after = login_throttler.is_blocked(throttle_key)
    if blocked:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Too many failed login attempts. Try again in {retry_after} seconds.",
        )

    user = (
        db.query(User)
        .options(joinedload(User.role), joinedload(User.doctor_profile))
        .filter(User.email == email)
        .first()
    )
    if not user or not verify_password(payload.password, user.hashed_password):
        login_throttler.record_failure(throttle_key)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated. Contact an administrator.",
        )

    login_throttler.reset(throttle_key)
    user.last_login_at = datetime.now(timezone.utc)
    record_audit(db, user=user, action="user.login", resource_type="user", resource_id=user.id, request=request)
    db.commit()

    access = create_access_token(user.id, user.role.name)
    refresh = create_refresh_token(user.id, user.role.name)
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=_serialize_user(user),
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh_tokens(payload: RefreshRequest, db: Session = Depends(get_db)):
    decoded = decode_token(payload.refresh_token)
    if not decoded or decoded.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token.",
        )
    user = (
        db.query(User)
        .options(joinedload(User.role), joinedload(User.doctor_profile))
        .filter(User.id == decoded.get("sub"))
        .first()
    )
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive.",
        )
    access = create_access_token(user.id, user.role.name)
    refresh = create_refresh_token(user.id, user.role.name)
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=_serialize_user(user),
    )


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    response = {
        "message": "If an account exists for this email, a password reset link has been prepared."
    }
    if user and not settings.is_production:
        # Demo/dev convenience only — never return reset tokens in production!
        response["dev_reset_token"] = create_reset_token(user.id, expires_minutes=30)
    return response


@router.post("/reset-password", response_model=MessageResponse)
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    decoded = decode_token(payload.token)
    if not decoded or decoded.get("type") != "password_reset":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired password reset token.",
        )
    user = db.query(User).filter(User.id == decoded.get("sub")).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    user.hashed_password = hash_password(payload.new_password)
    record_audit(db, user=user, action="user.password_reset", resource_type="user", resource_id=user.id)
    db.commit()
    return MessageResponse(message="Password has been reset successfully.")


@router.post("/verify-email", response_model=MessageResponse)
def verify_email(payload: VerifyEmailRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.verification_token == payload.token).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid verification token.")
    user.is_email_verified = True
    user.verification_token = None
    db.commit()
    return MessageResponse(message="Email verified successfully.")


@router.post("/logout", response_model=MessageResponse)
def logout(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    record_audit(db, user=current_user, action="user.logout", resource_type="user", resource_id=current_user.id, request=request)
    db.commit()
    return MessageResponse(message="Logged out successfully.")


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return _serialize_user(current_user)


@router.put("/me", response_model=UserOut)
def update_me(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()

    profile = current_user.doctor_profile
    if not profile:
        profile = DoctorProfile(user_id=current_user.id)
        db.add(profile)

    for field in ["specialization", "registration_number", "department", "phone", "hospital_name", "preferred_language", "bio"]:
        val = getattr(payload, field)
        if val is not None:
            setattr(profile, field, val)

    record_audit(db, user=current_user, action="user.profile_update", resource_type="user", resource_id=current_user.id)
    db.commit()
    db.refresh(current_user)
    return _serialize_user(current_user)
