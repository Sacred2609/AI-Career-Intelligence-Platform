from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.api.deps import get_current_student_profile
from app.core.database import get_db
from app.models.models import CareerGoal, CareerInterest, LearningPreference, StudentProfile
from app.schemas.schemas import CareerPreferencesResponse, CareerPreferencesUpdate
from app.services.evidence_service import log_evidence_event

router = APIRouter(prefix="/career-preferences", tags=["Career Preferences"])


@router.get("", response_model=CareerPreferencesResponse)
def get_career_preferences(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    interests = db.query(CareerInterest).filter(CareerInterest.student_id == profile.id).all()
    goals = db.query(CareerGoal).filter(CareerGoal.student_id == profile.id).all()
    prefs = db.query(LearningPreference).filter(LearningPreference.student_id == profile.id).all()

    return CareerPreferencesResponse(
        preferred_domains=[i.value for i in interests if i.interest_type == "domain"],
        target_roles=[i.value for i in interests if i.interest_type == "target_role"],
        preferred_industries=[i.value for i in interests if i.interest_type == "industry"],
        short_term_goals=[g.description for g in goals if g.goal_horizon == "short_term"],
        long_term_goals=[g.description for g in goals if g.goal_horizon == "long_term"],
        learning_preferences=[p.preference for p in prefs],
    )


@router.put("", response_model=CareerPreferencesResponse)
def update_career_preferences(
    payload: CareerPreferencesUpdate,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    db.query(CareerInterest).filter(CareerInterest.student_id == profile.id).delete()
    db.query(CareerGoal).filter(CareerGoal.student_id == profile.id).delete()
    db.query(LearningPreference).filter(LearningPreference.student_id == profile.id).delete()

    for interest_type, values in [
        ("domain", payload.preferred_domains),
        ("target_role", payload.target_roles),
        ("industry", payload.preferred_industries),
    ]:
        seen = set()
        for val in values:
            clean = val.strip()
            if clean and clean.lower() not in seen:
                seen.add(clean.lower())
                db.add(CareerInterest(student_id=profile.id, interest_type=interest_type, value=clean))

    for horizon, goals in [
        ("short_term", payload.short_term_goals),
        ("long_term", payload.long_term_goals),
    ]:
        for desc in goals:
            clean = desc.strip()
            if clean:
                db.add(CareerGoal(student_id=profile.id, goal_horizon=horizon, description=clean))

    seen_prefs = set()
    for pref in payload.learning_preferences:
        clean = pref.strip()
        if clean and clean.lower() not in seen_prefs:
            seen_prefs.add(clean.lower())
            db.add(LearningPreference(student_id=profile.id, preference=clean))

    log_evidence_event(
        db,
        student_id=profile.id,
        event_type="CAREER_PREFERENCES_UPDATED",
        entity_type="CareerPreferences",
        entity_id=str(profile.id),
        summary="Updated career interests, goals, and learning preferences",
    )
    db.commit()
    return payload
