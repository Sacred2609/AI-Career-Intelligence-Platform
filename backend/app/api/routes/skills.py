from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.api.deps import get_current_student_profile
from app.core.database import get_db
from app.models.models import EvidenceSource, Skill, StudentProfile, StudentSkill
from app.schemas.schemas import SkillCreate, SkillUpdate, StudentSkillResponse
from app.services.evidence_service import log_evidence_event, record_evidence

router = APIRouter(prefix="/skills", tags=["Skills"])


def _to_skill_response(ss: StudentSkill) -> StudentSkillResponse:
    return StudentSkillResponse(
        id=ss.id,
        skill_id=ss.skill_id,
        name=ss.skill.name,
        category=ss.skill.category,
        proficiency=ss.proficiency,
        primary_evidence_source=ss.primary_evidence_source,
        created_at=ss.created_at,
        updated_at=ss.updated_at,
    )


@router.get("", response_model=List[StudentSkillResponse])
def list_skills(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    items = (
        db.query(StudentSkill)
        .filter(StudentSkill.student_id == profile.id)
        .order_by(StudentSkill.updated_at.desc())
        .all()
    )
    return [_to_skill_response(item) for item in items]


@router.post("", response_model=StudentSkillResponse, status_code=status.HTTP_201_CREATED)
def add_skill(
    payload: SkillCreate,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    normalized_name = payload.name.strip()
    skill = db.query(Skill).filter(Skill.name.ilike(normalized_name)).first()
    if not skill:
        skill = Skill(name=normalized_name, category=payload.category.strip())
        db.add(skill)
        db.flush()

    existing = (
        db.query(StudentSkill)
        .filter(StudentSkill.student_id == profile.id, StudentSkill.skill_id == skill.id)
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This skill is already in your profile",
        )

    student_skill = StudentSkill(
        student_id=profile.id,
        skill_id=skill.id,
        proficiency=payload.proficiency,
        primary_evidence_source=EvidenceSource.SELF_REPORTED,
    )
    db.add(student_skill)
    db.flush()

    record_evidence(
        db,
        student_id=profile.id,
        skill_id=skill.id,
        evidence_source=EvidenceSource.SELF_REPORTED,
        description=payload.evidence_description or f"Self-reported proficiency: {payload.proficiency.value}",
    )
    log_evidence_event(
        db,
        student_id=profile.id,
        event_type="SKILL_ADDED",
        entity_type="StudentSkill",
        entity_id=str(student_skill.id),
        summary=f"Added skill '{skill.name}' ({payload.proficiency.value}) with SELF_REPORTED evidence",
    )
    db.commit()
    db.refresh(student_skill)
    return _to_skill_response(student_skill)


@router.put("/{skill_id}", response_model=StudentSkillResponse)
def update_skill(
    skill_id: UUID,
    payload: SkillUpdate,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    student_skill = (
        db.query(StudentSkill)
        .filter(StudentSkill.id == skill_id, StudentSkill.student_id == profile.id)
        .first()
    )
    if not student_skill:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill not found")

    if payload.proficiency is not None:
        student_skill.proficiency = payload.proficiency
    if payload.category is not None:
        student_skill.skill.category = payload.category.strip()

    log_evidence_event(
        db,
        student_id=profile.id,
        event_type="SKILL_UPDATED",
        entity_type="StudentSkill",
        entity_id=str(student_skill.id),
        summary=f"Updated skill '{student_skill.skill.name}'",
    )
    db.commit()
    db.refresh(student_skill)
    return _to_skill_response(student_skill)


@router.delete("/{skill_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_skill(
    skill_id: UUID,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    student_skill = (
        db.query(StudentSkill)
        .filter(StudentSkill.id == skill_id, StudentSkill.student_id == profile.id)
        .first()
    )
    if not student_skill:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill not found")

    skill_name = student_skill.skill.name
    db.delete(student_skill)
    log_evidence_event(
        db,
        student_id=profile.id,
        event_type="SKILL_DELETED",
        entity_type="StudentSkill",
        entity_id=str(skill_id),
        summary=f"Removed skill '{skill_name}' from profile",
    )
    db.commit()
    return None
