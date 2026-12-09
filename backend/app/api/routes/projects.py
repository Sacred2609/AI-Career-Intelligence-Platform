from datetime import datetime, timezone
from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.api.deps import get_current_student_profile
from app.core.database import get_db
from app.models.models import Evidence, EvidenceSource, Project, ProjectTechnology, Skill, StudentProfile
from app.models.phase5_models import (
    ProjectEvidenceLink,
    ProjectMilestone,
    ProjectPlan,
    ProjectTemplate,
    RepositoryAnalysis,
)
from app.schemas.schemas import ProjectCreate, ProjectResponse, ProjectUpdate
from app.services.evidence_service import log_evidence_event
from app.services.project_intelligence import (
    answer_project_question,
    generate_project_plan,
    recommend_projects,
    seed_project_templates,
)

router = APIRouter(prefix="/projects", tags=["Projects"])


def _to_project_response(project: Project) -> ProjectResponse:
    return ProjectResponse(
        id=project.id,
        student_id=project.student_id,
        title=project.title,
        description=project.description,
        technologies=[t.technology_name for t in project.technologies],
        project_url=project.project_url,
        github_url=project.github_url,
        completion_status=project.completion_status,
        created_at=project.created_at,
        updated_at=project.updated_at,
    )


@router.get("/recommendations")
def get_project_recommendations(
    category: Optional[str] = Query(None),
    difficulty: Optional[str] = Query(None),
    max_weeks: Optional[int] = Query(None),
    technology: Optional[str] = Query(None),
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    return recommend_projects(
        db,
        profile,
        category=category,
        difficulty=difficulty,
        max_weeks=max_weeks,
        technology=technology,
    )


@router.get("/templates")
def list_project_templates(
    db: Session = Depends(get_db),
):
    seed_project_templates(db)
    templates = db.query(ProjectTemplate).all()
    return [
        {
            "id": str(t.id),
            "title": t.title,
            "category": t.category,
            "difficulty": t.difficulty,
            "description": t.description,
            "problem_statement": t.problem_statement,
            "real_world_use_case": t.real_world_use_case,
            "required_skills": [s.strip() for s in t.required_skills.split(",") if s.strip()],
            "skills_developed": [s.strip() for s in t.skills_developed.split(",") if s.strip()],
            "technology_stack": [s.strip() for s in t.technology_stack.split(",") if s.strip()],
            "prerequisites": [s.strip() for s in t.prerequisites.split(",") if s.strip()],
            "estimated_duration_weeks": t.estimated_duration_weeks,
            "expected_deliverables": t.expected_deliverables,
            "suggested_features": t.suggested_features,
        }
        for t in templates
    ]


@router.get("/templates/{template_id}")
def get_project_template(template_id: UUID, db: Session = Depends(get_db)):
    seed_project_templates(db)
    t = db.query(ProjectTemplate).filter(ProjectTemplate.id == template_id).first()
    if not t:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project template not found")
    return {
        "id": str(t.id),
        "title": t.title,
        "category": t.category,
        "difficulty": t.difficulty,
        "description": t.description,
        "problem_statement": t.problem_statement,
        "real_world_use_case": t.real_world_use_case,
        "required_skills": [s.strip() for s in t.required_skills.split(",") if s.strip()],
        "skills_developed": [s.strip() for s in t.skills_developed.split(",") if s.strip()],
        "technology_stack": [s.strip() for s in t.technology_stack.split(",") if s.strip()],
        "prerequisites": [s.strip() for s in t.prerequisites.split(",") if s.strip()],
        "estimated_duration_weeks": t.estimated_duration_weeks,
        "expected_deliverables": t.expected_deliverables,
        "suggested_features": t.suggested_features,
    }


class MilestoneProgressRequest(BaseModel):
    is_completed: bool
    notes: Optional[str] = None


@router.put("/milestones/{milestone_id}/progress")
def update_milestone_progress(
    milestone_id: UUID,
    payload: MilestoneProgressRequest,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    ms = db.query(ProjectMilestone).filter(ProjectMilestone.id == milestone_id).first()
    if not ms or ms.plan.student_id != profile.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Milestone not found")
    ms.is_completed = payload.is_completed
    if payload.notes is not None:
        ms.notes = payload.notes
    ms.completed_at = datetime.now(timezone.utc) if payload.is_completed else None

    total = len(ms.plan.milestones)
    done = sum(1 for m in ms.plan.milestones if m.is_completed)
    ms.plan.progress = round((done / total) * 100) if total > 0 else 0
    db.commit()
    return {"id": str(ms.id), "is_completed": ms.is_completed, "plan_progress": ms.plan.progress}


@router.get("", response_model=List[ProjectResponse])
def list_projects(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    projects = (
        db.query(Project)
        .filter(Project.student_id == profile.id)
        .order_by(Project.updated_at.desc())
        .all()
    )
    return [_to_project_response(p) for p in projects]


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    project = Project(
        student_id=profile.id,
        title=payload.title,
        description=payload.description,
        project_url=payload.project_url,
        github_url=payload.github_url,
        completion_status=payload.completion_status,
    )
    db.add(project)
    db.flush()

    seen = set()
    for tech in payload.technologies:
        clean = tech.strip()
        if clean and clean.lower() not in seen:
            seen.add(clean.lower())
            db.add(ProjectTechnology(project_id=project.id, technology_name=clean))

    log_evidence_event(
        db,
        student_id=profile.id,
        event_type="PROJECT_ADDED",
        entity_type="Project",
        entity_id=str(project.id),
        summary=f"Added project '{project.title}'",
    )
    db.commit()
    db.refresh(project)
    return _to_project_response(project)


@router.put("/{project_id}", response_model=ProjectResponse)
def update_project(
    project_id: UUID,
    payload: ProjectUpdate,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    project = (
        db.query(Project)
        .filter(Project.id == project_id, Project.student_id == profile.id)
        .first()
    )
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    update_data = payload.model_dump(exclude_unset=True, exclude={"technologies"})
    for field, value in update_data.items():
        setattr(project, field, value)

    if payload.technologies is not None:
        db.query(ProjectTechnology).filter(ProjectTechnology.project_id == project.id).delete()
        seen = set()
        for tech in payload.technologies:
            clean = tech.strip()
            if clean and clean.lower() not in seen:
                seen.add(clean.lower())
                db.add(ProjectTechnology(project_id=project.id, technology_name=clean))

    log_evidence_event(
        db,
        student_id=profile.id,
        event_type="PROJECT_UPDATED",
        entity_type="Project",
        entity_id=str(project.id),
        summary=f"Updated project '{project.title}'",
    )
    db.commit()
    db.refresh(project)
    return _to_project_response(project)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: UUID,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    project = (
        db.query(Project)
        .filter(Project.id == project_id, Project.student_id == profile.id)
        .first()
    )
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    title = project.title
    db.delete(project)
    log_evidence_event(
        db,
        student_id=profile.id,
        event_type="PROJECT_DELETED",
        entity_type="Project",
        entity_id=str(project_id),
        summary=f"Deleted project '{title}'",
    )
    db.commit()
    return None


def _serialize_plan(plan: ProjectPlan) -> dict:
    return {
        "id": str(plan.id),
        "project_id": str(plan.project_id),
        "status": plan.status,
        "progress": plan.progress,
        "milestones": [
            {
                "id": str(m.id),
                "order_index": m.order_index,
                "title": m.title,
                "description": m.description,
                "required_skills": m.required_skills,
                "technologies": m.technologies,
                "dependencies": m.dependencies,
                "estimated_duration_days": m.estimated_duration_days,
                "expected_deliverables": m.expected_deliverables,
                "completion_criteria": m.completion_criteria,
                "is_completed": m.is_completed,
                "notes": m.notes,
            }
            for m in plan.milestones
        ],
    }


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(
    project_id: UUID,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    project = (
        db.query(Project)
        .filter(Project.id == project_id, Project.student_id == profile.id)
        .first()
    )
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return _to_project_response(project)


@router.post("/{project_id}/generate-plan")
def create_project_plan(
    project_id: UUID,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    project = (
        db.query(Project)
        .filter(Project.id == project_id, Project.student_id == profile.id)
        .first()
    )
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    plan = generate_project_plan(db, profile, project)
    return _serialize_plan(plan)


@router.get("/{project_id}/plan")
def get_project_plan(
    project_id: UUID,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    plan = (
        db.query(ProjectPlan)
        .filter(ProjectPlan.project_id == project_id, ProjectPlan.student_id == profile.id)
        .first()
    )
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project plan not found")
    return _serialize_plan(plan)


class AssistantQuestionRequest(BaseModel):
    question: str
    analysis_id: Optional[UUID] = None


@router.post("/{project_id}/assistant")
def ask_project_assistant(
    project_id: UUID,
    payload: AssistantQuestionRequest,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    project = (
        db.query(Project)
        .filter(Project.id == project_id, Project.student_id == profile.id)
        .first()
    )
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    analysis = None
    if payload.analysis_id:
        analysis = (
            db.query(RepositoryAnalysis)
            .filter(RepositoryAnalysis.id == payload.analysis_id, RepositoryAnalysis.student_id == profile.id)
            .first()
        )
    answer = answer_project_question(db, profile, project, payload.question, analysis=analysis)
    return {"answer": answer}


class ProjectEvidenceCreate(BaseModel):
    skill_name: str
    description: str
    supporting_reference: Optional[str] = None
    analysis_id: Optional[UUID] = None


@router.get("/{project_id}/evidence")
def list_project_evidence(
    project_id: UUID,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    project = (
        db.query(Project)
        .filter(Project.id == project_id, Project.student_id == profile.id)
        .first()
    )
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    links = (
        db.query(ProjectEvidenceLink)
        .filter(ProjectEvidenceLink.project_id == project.id, ProjectEvidenceLink.student_id == profile.id)
        .all()
    )
    return [
        {
            "id": str(link.id),
            "evidence_id": str(link.evidence_id),
            "skill_id": str(link.skill_id),
            "analysis_id": str(link.analysis_id) if link.analysis_id else None,
            "created_at": link.created_at.isoformat(),
        }
        for link in links
    ]


@router.post("/{project_id}/evidence", status_code=status.HTTP_201_CREATED)
def create_project_evidence(
    project_id: UUID,
    payload: ProjectEvidenceCreate,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: Session = Depends(get_db),
):
    project = (
        db.query(Project)
        .filter(Project.id == project_id, Project.student_id == profile.id)
        .first()
    )
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    skill = db.query(Skill).filter(Skill.name.ilike(payload.skill_name.strip())).first()
    if not skill:
        skill = Skill(name=payload.skill_name.strip(), category="Technical")
        db.add(skill)
        db.flush()

    ev = Evidence(
        student_id=profile.id,
        title=f"Project Evidence: {project.title} ({skill.name})",
        source=EvidenceSource.PROJECT,
        description=payload.description,
        reference_url=payload.supporting_reference or project.github_url or project.project_url,
    )
    db.add(ev)
    db.flush()

    link = ProjectEvidenceLink(
        student_id=profile.id,
        project_id=project.id,
        evidence_id=ev.id,
        skill_id=skill.id,
        analysis_id=payload.analysis_id,
    )
    db.add(link)
    db.commit()
    return {
        "id": str(link.id),
        "evidence_id": str(ev.id),
        "skill_name": skill.name,
        "source": ev.source.value,
        "description": ev.description,
    }
