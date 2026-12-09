from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.api.deps import get_current_student_profile
from app.core.database import get_db
from app.models.models import Certification, StudentProfile
from app.schemas.schemas import CertificationCreate, CertificationResponse, CertificationUpdate
from app.services.evidence_service import log_evidence_event

router = APIRouter(prefix="/certifications", tags=["Certifications"])


@router.get("", response_model=List[CertificationResponse])
def list_certifications(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    return (
        db.query(Certification)
        .filter(Certification.student_id == profile.id)
        .order_by(Certification.issue_date.desc())
        .all()
    )


@router.post("", response_model=CertificationResponse, status_code=status.HTTP_201_CREATED)
def create_certification(
    payload: CertificationCreate,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    cert = Certification(student_id=profile.id, **payload.model_dump())
    db.add(cert)
    db.flush()
    log_evidence_event(
        db,
        student_id=profile.id,
        event_type="CERTIFICATION_ADDED",
        entity_type="Certification",
        entity_id=str(cert.id),
        summary=f"Added certification '{cert.name}' from {cert.issuing_organization}",
    )
    db.commit()
    db.refresh(cert)
    return cert


@router.put("/{certification_id}", response_model=CertificationResponse)
def update_certification(
    certification_id: UUID,
    payload: CertificationUpdate,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    cert = (
        db.query(Certification)
        .filter(Certification.id == certification_id, Certification.student_id == profile.id)
        .first()
    )
    if not cert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Certification not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(cert, field, value)

    log_evidence_event(
        db,
        student_id=profile.id,
        event_type="CERTIFICATION_UPDATED",
        entity_type="Certification",
        entity_id=str(cert.id),
        summary=f"Updated certification '{cert.name}'",
    )
    db.commit()
    db.refresh(cert)
    return cert


@router.delete("/{certification_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_certification(
    certification_id: UUID,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    cert = (
        db.query(Certification)
        .filter(Certification.id == certification_id, Certification.student_id == profile.id)
        .first()
    )
    if not cert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Certification not found")

    name = cert.name
    db.delete(cert)
    log_evidence_event(
        db,
        student_id=profile.id,
        event_type="CERTIFICATION_DELETED",
        entity_type="Certification",
        entity_id=str(certification_id),
        summary=f"Deleted certification '{name}'",
    )
    db.commit()
    return None
