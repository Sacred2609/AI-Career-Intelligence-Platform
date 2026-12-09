from datetime import datetime, timezone
from fastapi import APIRouter, Depends, File, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.api.deps import get_current_student_profile
from app.core.database import get_db
from app.integrations.github_service import GitHubIntegrationHook
from app.integrations.resume_service import LocalResumeStorageHook
from app.models.models import IntegrationConsent, StudentProfile
from app.services.evidence_service import log_evidence_event

router = APIRouter(prefix="/integrations", tags=["Integrations"])


class ConsentRequest(BaseModel):
    provider: str
    consented: bool
    scope: str | None = None


@router.get("/consents")
def list_consents(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    return db.query(IntegrationConsent).filter(IntegrationConsent.student_id == profile.id).all()


@router.put("/consents")
def update_consent(
    payload: ConsentRequest,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    consent = (
        db.query(IntegrationConsent)
        .filter(
            IntegrationConsent.student_id == profile.id,
            IntegrationConsent.provider == payload.provider,
        )
        .first()
    )
    now = datetime.now(timezone.utc)
    if consent:
        consent.consented = payload.consented
        consent.scope = payload.scope
        consent.revoked_at = None if payload.consented else now
    else:
        consent = IntegrationConsent(
            student_id=profile.id,
            provider=payload.provider,
            consented=payload.consented,
            scope=payload.scope,
            revoked_at=None if payload.consented else now,
        )
        db.add(consent)

    log_evidence_event(
        db,
        student_id=profile.id,
        event_type="INTEGRATION_CONSENT_UPDATED",
        entity_type="IntegrationConsent",
        entity_id=payload.provider,
        summary=f"{'Granted' if payload.consented else 'Revoked'} consent for {payload.provider}",
    )
    db.commit()
    db.refresh(consent)
    return consent


@router.get("/github/authorize-url")
def get_github_authorize_url(profile: StudentProfile = Depends(get_current_student_profile)):
    hook = GitHubIntegrationHook()
    return {"authorize_url": hook.get_oauth_authorize_url(state=str(profile.id))}


@router.post("/resume/upload")
async def upload_resume(
    file: UploadFile = File(...),
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    storage = LocalResumeStorageHook()
    saved_path = await storage.save_resume(str(profile.id), file)
    log_evidence_event(
        db,
        student_id=profile.id,
        event_type="RESUME_UPLOADED",
        entity_type="Resume",
        entity_id=saved_path,
        summary="Uploaded PDF resume (queued for Phase 4 analysis)",
    )
    db.commit()
    return {"message": "Resume uploaded successfully", "filename": file.filename}
