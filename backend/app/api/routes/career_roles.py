from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.api.deps import get_current_admin_user
from app.core.database import get_db
from app.models.models import User
from app.models.phase2_models import CareerRole, RoleRequiredSkill
from app.services.seed_phase2 import seed_phase2_data

router = APIRouter(prefix="/career-roles", tags=["Career Roles"])


class RoleCreateRequest(BaseModel):
    title: str
    description: str
    industry: str
    review_status: str = "Curated - Pending External Review"


class RoleUpdateRequest(BaseModel):
    description: Optional[str] = None
    industry: Optional[str] = None
    review_status: Optional[str] = None


def _serialize_role(role: CareerRole) -> dict:
    return {
        "id": str(role.id),
        "title": role.title,
        "description": role.description,
        "industry": role.industry,
        "review_status": role.review_status,
        "last_reviewed_date": role.last_reviewed_date.isoformat() if role.last_reviewed_date else None,
        "required_skills_count": len(role.required_skills),
        "sources": [{"source_name": s.source_name, "source_url": s.source_url} for s in role.sources],
    }


def _serialize_role_skill(req: RoleRequiredSkill) -> dict:
    return {
        "id": str(req.id),
        "skill_id": str(req.skill_id),
        "skill_name": req.skill.name,
        "category": req.skill.category,
        "description": req.skill.description,
        "expected_proficiency": req.expected_proficiency.value,
        "importance": req.importance.value,
        "prerequisite_skill_id": str(req.prerequisite_skill_id) if req.prerequisite_skill_id else None,
        "prerequisite_skill_name": req.prerequisite_skill.name if req.prerequisite_skill else None,
        "why_required": req.why_required,
    }


@router.get("")
def list_career_roles(db: Session = Depends(get_db)):
    seed_phase2_data(db)
    roles = db.query(CareerRole).order_by(CareerRole.title).all()
    return [_serialize_role(r) for r in roles]


@router.get("/{role_id}")
def get_career_role(role_id: UUID, db: Session = Depends(get_db)):
    role = db.query(CareerRole).filter(CareerRole.id == role_id).first()
    if not role:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Career role not found")
    data = _serialize_role(role)
    data["required_skills"] = [_serialize_role_skill(rs) for rs in role.required_skills]
    return data


@router.get("/{role_id}/skills")
def get_career_role_skills(role_id: UUID, db: Session = Depends(get_db)):
    role = db.query(CareerRole).filter(CareerRole.id == role_id).first()
    if not role:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Career role not found")
    return [_serialize_role_skill(rs) for rs in role.required_skills]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_career_role(
    payload: RoleCreateRequest,
    _admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db),
):
    if db.query(CareerRole).filter(CareerRole.title == payload.title).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Role already exists")
    role = CareerRole(**payload.model_dump())
    db.add(role)
    db.commit()
    db.refresh(role)
    return _serialize_role(role)


@router.put("/{role_id}")
def update_career_role(
    role_id: UUID,
    payload: RoleUpdateRequest,
    _admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db),
):
    role = db.query(CareerRole).filter(CareerRole.id == role_id).first()
    if not role:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Career role not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(role, k, v)
    db.commit()
    db.refresh(role)
    return _serialize_role(role)


@router.delete("/{role_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_career_role(
    role_id: UUID,
    _admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db),
):
    role = db.query(CareerRole).filter(CareerRole.id == role_id).first()
    if not role:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Career role not found")
    db.delete(role)
    db.commit()
    return None
