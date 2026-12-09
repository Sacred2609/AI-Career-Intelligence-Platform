from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.api.deps import get_current_student_profile
from app.core.database import get_db
from app.models.models import Evidence, EvidenceEvent, StudentProfile
from app.schemas.schemas import EvidenceEventResponse, EvidenceResponse

router = APIRouter(prefix="/evidence", tags=["Evidence"])


def _to_evidence_response(ev: Evidence) -> EvidenceResponse:
    return EvidenceResponse(
        id=ev.id,
        student_id=ev.student_id,
        skill_id=ev.skill_id,
        skill_name=ev.skill.name,
        evidence_source=ev.evidence_source,
        description=ev.description,
        related_project_id=ev.related_project_id,
        created_at=ev.created_at,
        updated_at=ev.updated_at,
    )


@router.get("", response_model=List[EvidenceResponse])
def list_evidence(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    records = (
        db.query(Evidence)
        .filter(Evidence.student_id == profile.id)
        .order_by(Evidence.created_at.desc())
        .all()
    )
    return [_to_evidence_response(r) for r in records]


@router.get("/events", response_model=List[EvidenceEventResponse])
def list_evidence_events(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    return (
        db.query(EvidenceEvent)
        .filter(EvidenceEvent.student_id == profile.id)
        .order_by(EvidenceEvent.created_at.desc())
        .limit(50)
        .all()
    )


@router.get("/{evidence_id}", response_model=EvidenceResponse)
def get_evidence(
    evidence_id: UUID,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    record = (
        db.query(Evidence)
        .filter(Evidence.id == evidence_id, Evidence.student_id == profile.id)
        .first()
    )
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evidence record not found")
    return _to_evidence_response(record)
