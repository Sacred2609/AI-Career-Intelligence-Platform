from typing import Optional
from uuid import UUID
from sqlalchemy.orm import Session
from app.models.models import Evidence, EvidenceEvent, EvidenceSource


def record_evidence(
    db: Session,
    *,
    student_id: UUID,
    skill_id: UUID,
    evidence_source: EvidenceSource,
    description: str,
    related_project_id: Optional[UUID] = None,
) -> Evidence:
    """Append a new evidence record without overwriting historical evidence."""
    ev = Evidence(
        student_id=student_id,
        skill_id=skill_id,
        evidence_source=evidence_source,
        description=description,
        related_project_id=related_project_id,
    )
    db.add(ev)
    db.flush()
    return ev


def log_evidence_event(
    db: Session,
    *,
    student_id: UUID,
    event_type: str,
    entity_type: str,
    entity_id: Optional[str],
    summary: str,
) -> EvidenceEvent:
    """Record an immutable audit event for profile or evidence changes."""
    event = EvidenceEvent(
        student_id=student_id,
        event_type=event_type,
        entity_type=entity_type,
        entity_id=entity_id,
        summary=summary,
    )
    db.add(event)
    return event
