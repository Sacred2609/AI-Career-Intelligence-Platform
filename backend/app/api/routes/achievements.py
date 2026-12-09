from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.api.deps import get_current_student_profile
from app.core.database import get_db
from app.models.models import Achievement, StudentProfile
from app.schemas.schemas import AchievementCreate, AchievementResponse, AchievementUpdate
from app.services.evidence_service import log_evidence_event

router = APIRouter(prefix="/achievements", tags=["Achievements"])


@router.get("", response_model=List[AchievementResponse])
def list_achievements(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    return (
        db.query(Achievement)
        .filter(Achievement.student_id == profile.id)
        .order_by(Achievement.achieved_date.desc())
        .all()
    )


@router.post("", response_model=AchievementResponse, status_code=status.HTTP_201_CREATED)
def create_achievement(
    payload: AchievementCreate,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    ach = Achievement(student_id=profile.id, **payload.model_dump())
    db.add(ach)
    db.flush()
    log_evidence_event(
        db,
        student_id=profile.id,
        event_type="ACHIEVEMENT_ADDED",
        entity_type="Achievement",
        entity_id=str(ach.id),
        summary=f"Added achievement '{ach.title}'",
    )
    db.commit()
    db.refresh(ach)
    return ach


@router.put("/{achievement_id}", response_model=AchievementResponse)
def update_achievement(
    achievement_id: UUID,
    payload: AchievementUpdate,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    ach = (
        db.query(Achievement)
        .filter(Achievement.id == achievement_id, Achievement.student_id == profile.id)
        .first()
    )
    if not ach:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Achievement not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(ach, field, value)

    log_evidence_event(
        db,
        student_id=profile.id,
        event_type="ACHIEVEMENT_UPDATED",
        entity_type="Achievement",
        entity_id=str(ach.id),
        summary=f"Updated achievement '{ach.title}'",
    )
    db.commit()
    db.refresh(ach)
    return ach


@router.delete("/{achievement_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_achievement(
    achievement_id: UUID,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    ach = (
        db.query(Achievement)
        .filter(Achievement.id == achievement_id, Achievement.student_id == profile.id)
        .first()
    )
    if not ach:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Achievement not found")

    title = ach.title
    db.delete(ach)
    log_evidence_event(
        db,
        student_id=profile.id,
        event_type="ACHIEVEMENT_DELETED",
        entity_type="Achievement",
        entity_id=str(achievement_id),
        summary=f"Deleted achievement '{title}'",
    )
    db.commit()
    return None
