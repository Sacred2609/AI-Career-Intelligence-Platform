from datetime import datetime, timezone
from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.api.deps import get_current_student_profile
from app.core.database import get_db
from app.models.models import StudentProfile
from app.models.phase2_models import CareerRole
from app.models.phase3_models import (
    LearningPace,
    Roadmap,
    RoadmapChangeHistory,
    RoadmapMilestone,
    RoadmapMonth,
    RoadmapPreference,
    RoadmapSemester,
    RoadmapTask,
    RoadmapVersion,
    RoadmapWeek,
    TaskDependency,
    TaskProgress,
    TaskStatus,
)
from app.services.roadmap_engine import generate_roadmap, replan_roadmap, suggest_career_paths
from app.services.seed_phase2 import seed_phase2_data

router = APIRouter(prefix="/roadmap", tags=["Career Roadmap"])


class GenerateRoadmapRequest(BaseModel):
    career_role_id: UUID
    reason: Optional[str] = "Initial personalized roadmap generation"


class TaskProgressRequest(BaseModel):
    status: TaskStatus
    progress_notes: Optional[str] = None


class RoadmapPreferenceRequest(BaseModel):
    hours_per_week: int = Field(ge=1, le=80)
    preferred_days: str
    session_duration_minutes: int = Field(ge=15, le=240)
    preferred_format: str
    learning_pace: LearningPace


class ReplanRequest(BaseModel):
    reason: str = "Student requested adaptive roadmap update"


def _serialize_task(t: RoadmapTask, db: Session) -> dict:
    deps = db.query(TaskDependency).filter(TaskDependency.task_id == t.id).all()
    return {
        "id": str(t.id),
        "roadmap_id": str(t.roadmap_id),
        "semester_id": str(t.semester_id),
        "month_id": str(t.month_id),
        "week_id": str(t.week_id),
        "title": t.title,
        "description": t.description,
        "task_type": t.task_type.value,
        "associated_skill": t.associated_skill.name if t.associated_skill else None,
        "difficulty": t.difficulty,
        "estimated_duration_hours": t.estimated_duration_hours,
        "learning_objective": t.learning_objective,
        "practical_exercise": t.practical_exercise,
        "expected_deliverable": t.expected_deliverable,
        "completion_criteria": t.completion_criteria,
        "recommendation_reason": t.recommendation_reason,
        "status": t.status.value,
        "order_index": t.order_index,
        "prerequisite_task_ids": [str(d.prerequisite_task_id) for d in deps],
        "resources": [
            {
                "id": str(r.id),
                "title": r.title,
                "url": r.url,
                "resource_type": r.resource_type,
                "platform": r.platform,
                "cost_category": r.cost_category,
            }
            for r in t.resources
        ],
        "progress_notes": t.progress.progress_notes if t.progress else None,
    }


def _serialize_roadmap(rm: Roadmap, db: Session) -> dict:
    tasks = (
        db.query(RoadmapTask)
        .filter(RoadmapTask.roadmap_id == rm.id)
        .order_by(RoadmapTask.order_index)
        .all()
    )
    total = len(tasks)
    completed = sum(1 for t in tasks if t.status == TaskStatus.COMPLETED)
    in_progress = sum(1 for t in tasks if t.status == TaskStatus.IN_PROGRESS)
    pct = round((completed / total) * 100) if total > 0 else 0

    return {
        "id": str(rm.id),
        "student_id": str(rm.student_id),
        "career_role_id": str(rm.career_role_id),
        "role_title": rm.career_role.title,
        "current_version": rm.current_version,
        "status": rm.status,
        "workload_note": rm.workload_note,
        "created_at": rm.created_at.isoformat(),
        "updated_at": rm.updated_at.isoformat(),
        "progress": {
            "total_tasks": total,
            "completed_tasks": completed,
            "in_progress_tasks": in_progress,
            "pending_tasks": total - completed - in_progress,
            "percentage": pct,
        },
        "semesters": [
            {
                "id": str(s.id),
                "semester_number": s.semester_number,
                "title": s.title,
                "objectives": s.objectives,
                "expected_outcomes": s.expected_outcomes,
                "months": [
                    {
                        "id": str(m.id),
                        "month_number": m.month_number,
                        "title": m.title,
                        "objectives": m.objectives,
                        "completion_criteria": m.completion_criteria,
                        "weeks": [
                            {
                                "id": str(w.id),
                                "week_number": w.week_number,
                                "title": w.title,
                                "objectives": w.objectives,
                                "tasks": [_serialize_task(t, db) for t in sorted(w.tasks, key=lambda x: x.order_index)],
                            }
                            for w in sorted(m.weeks, key=lambda x: x.week_number)
                        ],
                    }
                    for m in sorted(s.months, key=lambda x: x.month_number)
                ],
            }
            for s in sorted(rm.semesters, key=lambda x: x.semester_number)
        ],
        "milestones": [
            {
                "id": str(ms.id),
                "semester_number": ms.semester_number,
                "title": ms.title,
                "description": ms.description,
                "completion_criteria": ms.completion_criteria,
                "is_completed": ms.is_completed,
            }
            for ms in rm.milestones
        ],
    }


def _get_student_roadmap(db: Session, profile: StudentProfile, roadmap_id: UUID) -> Roadmap:
    rm = (
        db.query(Roadmap)
        .filter(Roadmap.id == roadmap_id, Roadmap.student_id == profile.id)
        .first()
    )
    if not rm:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Roadmap not found")
    return rm


@router.get("/suggestions")
def get_career_suggestions(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    seed_phase2_data(db)
    return suggest_career_paths(db, profile)


@router.post("/generate", status_code=status.HTTP_201_CREATED)
def create_roadmap(
    payload: GenerateRoadmapRequest,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    seed_phase2_data(db)
    role = db.query(CareerRole).filter(CareerRole.id == payload.career_role_id).first()
    if not role:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Career role not found")
    rm = generate_roadmap(db, profile, role, reason=payload.reason or "Initial personalized roadmap generation")
    return _serialize_roadmap(rm, db)


@router.get("/current")
def get_current_roadmap(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    rm = (
        db.query(Roadmap)
        .filter(Roadmap.student_id == profile.id)
        .order_by(Roadmap.updated_at.desc())
        .first()
    )
    if not rm:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No roadmap found")
    return _serialize_roadmap(rm, db)


@router.get("/history")
def get_roadmap_history(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    rms = (
        db.query(Roadmap)
        .filter(Roadmap.student_id == profile.id)
        .order_by(Roadmap.created_at.desc())
        .all()
    )
    return [
        {
            "id": str(r.id),
            "role_title": r.career_role.title,
            "current_version": r.current_version,
            "status": r.status,
            "created_at": r.created_at.isoformat(),
        }
        for r in rms
    ]


@router.get("/preferences")
def get_preferences(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    pref = db.query(RoadmapPreference).filter(RoadmapPreference.student_id == profile.id).first()
    if not pref:
        pref = RoadmapPreference(student_id=profile.id)
        db.add(pref)
        db.commit()
        db.refresh(pref)
    return {
        "hours_per_week": pref.hours_per_week,
        "preferred_days": pref.preferred_days,
        "session_duration_minutes": pref.session_duration_minutes,
        "preferred_format": pref.preferred_format,
        "learning_pace": pref.learning_pace.value,
    }


@router.put("/preferences")
def update_preferences(
    payload: RoadmapPreferenceRequest,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    pref = db.query(RoadmapPreference).filter(RoadmapPreference.student_id == profile.id).first()
    if not pref:
        pref = RoadmapPreference(student_id=profile.id, **payload.model_dump())
        db.add(pref)
    else:
        for k, v in payload.model_dump().items():
            setattr(pref, k, v)
    db.commit()
    db.refresh(pref)
    return {
        "hours_per_week": pref.hours_per_week,
        "preferred_days": pref.preferred_days,
        "session_duration_minutes": pref.session_duration_minutes,
        "preferred_format": pref.preferred_format,
        "learning_pace": pref.learning_pace.value,
    }


@router.post("/replan")
def replan_current_roadmap(
    payload: ReplanRequest,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    rm = (
        db.query(Roadmap)
        .filter(Roadmap.student_id == profile.id)
        .order_by(Roadmap.updated_at.desc())
        .first()
    )
    if not rm:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No active roadmap found")
    updated = replan_roadmap(db, profile, rm, payload.reason)
    return _serialize_roadmap(updated, db)


@router.get("/change-history")
def get_change_history(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(RoadmapChangeHistory)
        .join(Roadmap)
        .filter(Roadmap.student_id == profile.id)
        .order_by(RoadmapChangeHistory.created_at.desc())
        .all()
    )
    return [
        {
            "id": str(c.id),
            "roadmap_id": str(c.roadmap_id),
            "previous_version": c.previous_version,
            "new_version": c.new_version,
            "change_description": c.change_description,
            "created_at": c.created_at.isoformat(),
        }
        for c in rows
    ]


@router.get("/progress")
def get_overall_progress(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    rm = (
        db.query(Roadmap)
        .filter(Roadmap.student_id == profile.id)
        .order_by(Roadmap.updated_at.desc())
        .first()
    )
    if not rm:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No roadmap found")
    return _serialize_roadmap(rm, db)["progress"]


@router.get("/milestones")
def get_milestones(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    rm = (
        db.query(Roadmap)
        .filter(Roadmap.student_id == profile.id)
        .order_by(Roadmap.updated_at.desc())
        .first()
    )
    if not rm:
        return []
    return _serialize_roadmap(rm, db)["milestones"]


@router.get("/tasks/{task_id}")
def get_task_detail(
    task_id: UUID,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    task = (
        db.query(RoadmapTask)
        .join(Roadmap)
        .filter(RoadmapTask.id == task_id, Roadmap.student_id == profile.id)
        .first()
    )
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return _serialize_task(task, db)


@router.put("/tasks/{task_id}/progress")
def update_task_progress(
    task_id: UUID,
    payload: TaskProgressRequest,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    task = (
        db.query(RoadmapTask)
        .join(Roadmap)
        .filter(RoadmapTask.id == task_id, Roadmap.student_id == profile.id)
        .first()
    )
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    now = datetime.now(timezone.utc)
    task.status = payload.status
    prog = db.query(TaskProgress).filter(TaskProgress.task_id == task.id).first()
    if not prog:
        prog = TaskProgress(
            student_id=profile.id,
            task_id=task.id,
            status=payload.status,
            progress_notes=payload.progress_notes,
            started_at=now if payload.status == TaskStatus.IN_PROGRESS else None,
            completed_at=now if payload.status == TaskStatus.COMPLETED else None,
        )
        db.add(prog)
    else:
        prog.status = payload.status
        if payload.progress_notes is not None:
            prog.progress_notes = payload.progress_notes
        if payload.status == TaskStatus.IN_PROGRESS and not prog.started_at:
            prog.started_at = now
        if payload.status == TaskStatus.COMPLETED:
            prog.completed_at = now

    db.commit()
    db.refresh(task)
    return _serialize_task(task, db)


@router.get("/{roadmap_id}")
def get_roadmap(
    roadmap_id: UUID,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    rm = _get_student_roadmap(db, profile, roadmap_id)
    return _serialize_roadmap(rm, db)


@router.get("/{roadmap_id}/versions")
def get_roadmap_versions(
    roadmap_id: UUID,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    rm = _get_student_roadmap(db, profile, roadmap_id)
    return [
        {
            "id": str(v.id),
            "version_number": v.version_number,
            "generation_reason": v.generation_reason,
            "snapshot": v.snapshot,
            "created_at": v.created_at.isoformat(),
        }
        for v in sorted(rm.versions, key=lambda x: x.version_number, reverse=True)
    ]


@router.get("/{roadmap_id}/semesters")
def get_roadmap_semesters(
    roadmap_id: UUID,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    rm = _get_student_roadmap(db, profile, roadmap_id)
    return _serialize_roadmap(rm, db)["semesters"]


@router.get("/{roadmap_id}/months")
def get_roadmap_months(
    roadmap_id: UUID,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    rm = _get_student_roadmap(db, profile, roadmap_id)
    return [m for s in _serialize_roadmap(rm, db)["semesters"] for m in s["months"]]


@router.get("/{roadmap_id}/weeks")
def get_roadmap_weeks(
    roadmap_id: UUID,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    rm = _get_student_roadmap(db, profile, roadmap_id)
    return [w for s in _serialize_roadmap(rm, db)["semesters"] for m in s["months"] for w in m["weeks"]]


@router.get("/{roadmap_id}/tasks")
def get_roadmap_tasks(
    roadmap_id: UUID,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    rm = _get_student_roadmap(db, profile, roadmap_id)
    tasks = (
        db.query(RoadmapTask)
        .filter(RoadmapTask.roadmap_id == rm.id)
        .order_by(RoadmapTask.order_index)
        .all()
    )
    return [_serialize_task(t, db) for t in tasks]
