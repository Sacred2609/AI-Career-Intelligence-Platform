from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.api.deps import get_current_student_profile
from app.core.database import get_db
from app.models.models import StudentProfile
from app.models.phase2_models import (
    CareerRole,
    GapClassification,
    RecommendationProgress,
    RecommendationStatus,
    SkillGapAnalysis,
    SkillGapResult,
    SkillRecommendation,
)
from app.services.seed_phase2 import seed_phase2_data
from app.services.skill_gap_engine import run_skill_gap_analysis

router = APIRouter(prefix="/skill-gap", tags=["Skill Gap Analysis"])


class CompareRequest(BaseModel):
    role_ids: List[UUID]


class ProgressUpdateRequest(BaseModel):
    status: RecommendationStatus


def _serialize_result(r: SkillGapResult) -> dict:
    return {
        "id": str(r.id),
        "skill_id": str(r.skill_id),
        "skill_name": r.skill.name,
        "category": r.skill.category,
        "description": r.skill.description,
        "classification": r.classification.value,
        "required_proficiency": r.required_proficiency.value,
        "supported_proficiency": r.supported_proficiency.value if r.supported_proficiency else None,
        "evidence_source": r.evidence_source,
        "importance": r.importance.value,
        "priority": r.priority.value,
        "explanation": r.explanation,
        "priority_explanation": r.priority_explanation,
        "evidence_snapshot": r.evidence_snapshot,
        "recommendations": [
            {
                "id": str(rec.id),
                "recommendation": rec.recommendation,
                "resource_title": rec.resource_title,
                "resource_url": rec.resource_url,
                "difficulty": rec.difficulty,
                "expected_outcome": rec.expected_outcome,
                "status": rec.progress.status.value if rec.progress else RecommendationStatus.NOT_STARTED.value,
            }
            for rec in r.recommendations
        ],
    }


def _serialize_analysis(a: SkillGapAnalysis) -> dict:
    counts = {c.value: 0 for c in GapClassification}
    for r in a.results:
        counts[r.classification.value] += 1
    return {
        "id": str(a.id),
        "student_id": str(a.student_id),
        "career_role_id": str(a.career_role_id),
        "role_title": a.career_role.title,
        "rubric_version": a.rubric_version,
        "analysis_date": a.analysis_date.isoformat(),
        "analysis_summary": a.analysis_summary,
        "total_required_skills": len(a.results),
        "counts": counts,
        "results": [_serialize_result(r) for r in a.results],
    }


@router.post("/analyze/{role_id}", status_code=status.HTTP_201_CREATED)
def analyze_skill_gap(
    role_id: UUID,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    seed_phase2_data(db)
    role = db.query(CareerRole).filter(CareerRole.id == role_id).first()
    if not role:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Career role not found")
    analysis = run_skill_gap_analysis(db, profile, role)
    return _serialize_analysis(analysis)


@router.get("/latest")
def get_latest_analysis(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    analysis = (
        db.query(SkillGapAnalysis)
        .filter(SkillGapAnalysis.student_id == profile.id)
        .order_by(SkillGapAnalysis.analysis_date.desc())
        .first()
    )
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No skill gap analysis found")
    return _serialize_analysis(analysis)


@router.get("/history")
def get_analysis_history(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    analyses = (
        db.query(SkillGapAnalysis)
        .filter(SkillGapAnalysis.student_id == profile.id)
        .order_by(SkillGapAnalysis.analysis_date.desc())
        .all()
    )
    return [
        {
            "id": str(a.id),
            "career_role_id": str(a.career_role_id),
            "role_title": a.career_role.title,
            "rubric_version": a.rubric_version,
            "analysis_date": a.analysis_date.isoformat(),
            "total_required_skills": len(a.results),
        }
        for a in analyses
    ]


@router.get("/recommendations")
def list_recommendations(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    latest = (
        db.query(SkillGapAnalysis)
        .filter(SkillGapAnalysis.student_id == profile.id)
        .order_by(SkillGapAnalysis.analysis_date.desc())
        .first()
    )
    if not latest:
        return []
    recs = []
    for r in latest.results:
        for rec in r.recommendations:
            recs.append(
                {
                    "id": str(rec.id),
                    "skill_name": r.skill.name,
                    "priority": r.priority.value,
                    "recommendation": rec.recommendation,
                    "resource_title": rec.resource_title,
                    "resource_url": rec.resource_url,
                    "difficulty": rec.difficulty,
                    "expected_outcome": rec.expected_outcome,
                    "status": rec.progress.status.value if rec.progress else RecommendationStatus.NOT_STARTED.value,
                }
            )
    return recs


@router.put("/recommendations/{recommendation_id}/progress")
def update_recommendation_progress(
    recommendation_id: UUID,
    payload: ProgressUpdateRequest,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    rec = (
        db.query(SkillRecommendation)
        .join(SkillGapResult)
        .join(SkillGapAnalysis)
        .filter(
            SkillRecommendation.id == recommendation_id,
            SkillGapAnalysis.student_id == profile.id,
        )
        .first()
    )
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recommendation not found")

    prog = db.query(RecommendationProgress).filter(RecommendationProgress.recommendation_id == rec.id).first()
    if prog:
        prog.status = payload.status
    else:
        prog = RecommendationProgress(
            student_id=profile.id,
            recommendation_id=rec.id,
            status=payload.status,
        )
        db.add(prog)
    db.commit()
    return {"id": str(rec.id), "status": payload.status.value}


@router.post("/compare")
def compare_career_roles(
    payload: CompareRequest,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    if len(payload.role_ids) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Select at least 2 career roles to compare.",
        )
    seed_phase2_data(db)
    comparisons = []
    skill_map: dict[str, dict] = {}
    for rid in payload.role_ids:
        role = db.query(CareerRole).filter(CareerRole.id == rid).first()
        if not role:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Role {rid} not found")
        analysis = run_skill_gap_analysis(db, profile, role)
        comparisons.append(_serialize_analysis(analysis))
        for r in analysis.results:
            entry = skill_map.setdefault(r.skill.name, {"skill_name": r.skill.name, "roles": {}})
            entry["roles"][role.title] = {
                "expected_proficiency": r.required_proficiency.value,
                "classification": r.classification.value,
            }

    shared_skills = [s for s, info in skill_map.items() if len(info["roles"]) > 1]
    return {
        "comparisons": comparisons,
        "shared_skills": shared_skills,
        "matrix": list(skill_map.values()),
    }


@router.get("/{analysis_id}")
def get_analysis_by_id(
    analysis_id: UUID,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    analysis = (
        db.query(SkillGapAnalysis)
        .filter(SkillGapAnalysis.id == analysis_id, SkillGapAnalysis.student_id == profile.id)
        .first()
    )
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found")
    return _serialize_analysis(analysis)


@router.get("/{analysis_id}/skills")
def get_analysis_skills(
    analysis_id: UUID,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    analysis = (
        db.query(SkillGapAnalysis)
        .filter(SkillGapAnalysis.id == analysis_id, SkillGapAnalysis.student_id == profile.id)
        .first()
    )
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found")
    return [_serialize_result(r) for r in analysis.results]


@router.get("/{analysis_id}/skills/{skill_id}")
def get_analysis_skill_detail(
    analysis_id: UUID,
    skill_id: UUID,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    result = (
        db.query(SkillGapResult)
        .join(SkillGapAnalysis)
        .filter(
            SkillGapAnalysis.id == analysis_id,
            SkillGapAnalysis.student_id == profile.id,
            SkillGapResult.skill_id == skill_id,
        )
        .first()
    )
    if not result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill gap result not found")
    return _serialize_result(result)
