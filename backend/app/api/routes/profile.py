from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.api.deps import get_current_student_profile, get_current_user
from app.core.database import get_db
from app.models.models import AcademicDetail, StudentProfile, User
from app.schemas.schemas import (
    AcademicDetailBase,
    AcademicDetailResponse,
    ProfileCreate,
    ProfileResponse,
    ProfileUpdate,
)
from app.services.completion_service import calculate_profile_completion
from app.services.evidence_service import log_evidence_event

router = APIRouter(prefix="/profile", tags=["Profile"])


def _build_profile_response(profile: StudentProfile) -> ProfileResponse:
    resp = ProfileResponse.model_validate(profile)
    resp.completion = calculate_profile_completion(profile)
    return resp


@router.get("", response_model=ProfileResponse)
def get_profile(profile: StudentProfile = Depends(get_current_student_profile)):
    return _build_profile_response(profile)


@router.post("", response_model=ProfileResponse, status_code=status.HTTP_201_CREATED)
def create_profile(
    payload: ProfileCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Profile already exists")

    profile = StudentProfile(user_id=current_user.id, **payload.model_dump())
    db.add(profile)
    db.flush()

    log_evidence_event(
        db,
        student_id=profile.id,
        event_type="PROFILE_CREATED",
        entity_type="StudentProfile",
        entity_id=str(profile.id),
        summary=f"Created student profile for {profile.full_name}",
    )
    db.commit()
    db.refresh(profile)
    return _build_profile_response(profile)


@router.put("", response_model=ProfileResponse)
def update_profile(
    payload: ProfileUpdate,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(profile, field, value)

    log_evidence_event(
        db,
        student_id=profile.id,
        event_type="PROFILE_UPDATED",
        entity_type="StudentProfile",
        entity_id=str(profile.id),
        summary=f"Updated profile fields: {', '.join(update_data.keys()) or 'none'}",
    )
    db.commit()
    db.refresh(profile)
    return _build_profile_response(profile)


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def delete_profile(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    db.delete(profile)
    db.commit()
    return None


@router.get("/academic", response_model=AcademicDetailResponse)
def get_academic_details(profile: StudentProfile = Depends(get_current_student_profile)):
    if not profile.academic_details:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Academic details not found")
    return profile.academic_details


@router.put("/academic", response_model=AcademicDetailResponse)
def upsert_academic_details(
    payload: AcademicDetailBase,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    academic = profile.academic_details
    if academic:
        for field, value in payload.model_dump().items():
            setattr(academic, field, value)
        event_type = "ACADEMIC_UPDATED"
    else:
        academic = AcademicDetail(student_id=profile.id, **payload.model_dump())
        db.add(academic)
        event_type = "ACADEMIC_CREATED"

    db.flush()
    log_evidence_event(
        db,
        student_id=profile.id,
        event_type=event_type,
        entity_type="AcademicDetail",
        entity_id=str(academic.id),
        summary=f"Saved academic details: {academic.degree} in {academic.branch}",
    )
    db.commit()
    db.refresh(academic)
    return academic
