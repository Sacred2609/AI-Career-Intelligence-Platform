import json
from uuid import UUID
from sqlalchemy.orm import Session
from app.models.models import StudentProfile
from app.models.phase2_models import (
    CareerRole,
    GapClassification,
    RoleRequiredSkill,
    SkillGapAnalysis,
    SkillGapResult,
    SkillResource,
)
from app.models.phase3_models import (
    LearningPace,
    Roadmap,
    RoadmapChangeHistory,
    RoadmapMilestone,
    RoadmapMonth,
    RoadmapPreference,
    RoadmapResource,
    RoadmapSemester,
    RoadmapTask,
    RoadmapVersion,
    RoadmapWeek,
    TaskDependency,
    TaskStatus,
    TaskType,
)
from app.services.evidence_service import log_evidence_event
from app.services.skill_gap_engine import run_skill_gap_analysis


def suggest_career_paths(db: Session, profile: StudentProfile) -> list[dict]:
    """Suggest suitable career paths based on Phase 1 skills & interests."""
    roles = db.query(CareerRole).all()
    student_skill_names = {ss.skill.name.lower() for ss in profile.student_skills}
    interest_values = {ci.value.lower() for ci in profile.career_interests}

    suggestions = []
    for role in roles:
        req_names = [r.skill.name for r in role.required_skills]
        matched = [n for n in req_names if n.lower() in student_skill_names]
        to_develop = [n for n in req_names if n.lower() not in student_skill_names]
        interest_match = role.title.lower() in interest_values or role.industry.lower() in interest_values

        score = len(matched) * 2 + (3 if interest_match else 0)
        reason = (
            f"Matches {len(matched)} of your existing skills"
            + (" and aligns with your stated career interests." if interest_match else ".")
        )
        suggestions.append(
            {
                "role_id": str(role.id),
                "career_title": role.title,
                "industry": role.industry,
                "description": role.description,
                "existing_skills": matched,
                "skills_to_develop": to_develop,
                "suitability_reason": reason,
                "required_competencies": req_names,
                "_score": score,
            }
        )
    suggestions.sort(key=lambda x: x["_score"], reverse=True)
    for s in suggestions:
        s.pop("_score", None)
    return suggestions


def _topological_sort_gaps(
    gap_results: list[SkillGapResult],
    role_reqs: list[RoleRequiredSkill],
) -> list[SkillGapResult]:
    """Order gap results so prerequisites always precede dependent skills."""
    prereq_map: dict[UUID, UUID | None] = {
        r.skill_id: r.prerequisite_skill_id for r in role_reqs
    }
    by_skill: dict[UUID, SkillGapResult] = {g.skill_id: g for g in gap_results}
    ordered: list[SkillGapResult] = []
    visited: set[UUID] = set()

    def visit(skill_id: UUID):
        if skill_id in visited or skill_id not in by_skill:
            return
        visited.add(skill_id)
        prereq_id = prereq_map.get(skill_id)
        if prereq_id and prereq_id in by_skill:
            visit(prereq_id)
        ordered.append(by_skill[skill_id])

    for g in gap_results:
        visit(g.skill_id)
    return ordered


def _get_or_create_preferences(db: Session, profile: StudentProfile) -> RoadmapPreference:
    pref = db.query(RoadmapPreference).filter(RoadmapPreference.student_id == profile.id).first()
    if not pref:
        pref = RoadmapPreference(student_id=profile.id)
        db.add(pref)
        db.flush()
    return pref


def generate_roadmap(
    db: Session,
    profile: StudentProfile,
    role: CareerRole,
    reason: str = "Initial personalized roadmap generation",
) -> Roadmap:
    pref = _get_or_create_preferences(db, profile)

    # Retrieve latest Phase 2 analysis for this role, or run a fresh one
    analysis = (
        db.query(SkillGapAnalysis)
        .filter(
            SkillGapAnalysis.student_id == profile.id,
            SkillGapAnalysis.career_role_id == role.id,
        )
        .order_by(SkillGapAnalysis.analysis_date.desc())
        .first()
    )
    if not analysis:
        analysis = run_skill_gap_analysis(db, profile, role)

    actionable_gaps = [
        r for r in analysis.results if r.classification != GapClassification.DEMONSTRATED
    ]
    ordered_gaps = _topological_sort_gaps(actionable_gaps, role.required_skills)

    # Calculate workload
    hours_per_task = 6.0 if pref.learning_pace == LearningPace.BALANCED else (4.0 if pref.learning_pace == LearningPace.INTENSIVE else 8.0)
    total_hours = len(ordered_gaps) * 2 * hours_per_task
    weekly_capacity = max(1, pref.hours_per_week)
    estimated_weeks = max(1, round(total_hours / weekly_capacity))
    workload_note = (
        f"Estimated {int(total_hours)} hours across {estimated_weeks} week(s) at {weekly_capacity} hrs/week ({pref.learning_pace.value} pace)."
    )

    roadmap = Roadmap(
        student_id=profile.id,
        career_role_id=role.id,
        current_version=1,
        status="Active",
        workload_note=workload_note,
    )
    db.add(roadmap)
    db.flush()

    start_sem = profile.academic_details.current_semester if profile.academic_details else 1
    sem = RoadmapSemester(
        roadmap_id=roadmap.id,
        semester_number=start_sem,
        title=f"Semester {start_sem}: {role.title} Foundation & Core Gaps",
        objectives=f"Close priority skill gaps for {role.title} while respecting prerequisites.",
        expected_outcomes=f"Build verifiable project and assessment evidence for {len(ordered_gaps)} target skills.",
    )
    db.add(sem)
    db.flush()

    month = RoadmapMonth(
        semester_id=sem.id,
        month_number=1,
        title="Month 1: Core Foundations & Applied Practice",
        objectives="Complete prerequisite learning modules and initial hands-on exercises.",
        completion_criteria="All foundational tasks and mini-project deliverables completed.",
    )
    db.add(month)
    db.flush()

    # Create weeks & tasks in topological order
    skill_to_last_task: dict[UUID, RoadmapTask] = {}
    prereq_map = {r.skill_id: r.prerequisite_skill_id for r in role.required_skills}
    order_idx = 0

    for idx, gap in enumerate(ordered_gaps):
        week_num = (idx // 2) + 1
        week = (
            db.query(RoadmapWeek)
            .filter(RoadmapWeek.month_id == month.id, RoadmapWeek.week_number == week_num)
            .first()
        )
        if not week:
            week = RoadmapWeek(
                month_id=month.id,
                week_number=week_num,
                title=f"Week {week_num}: Targeted Skill Building",
                objectives=f"Focus on {gap.skill.name} and applied exercises.",
            )
            db.add(week)
            db.flush()

        # Task 1: Learning / Assessment
        t_learn = RoadmapTask(
            roadmap_id=roadmap.id,
            semester_id=sem.id,
            month_id=month.id,
            week_id=week.id,
            title=f"Master {gap.skill.name} Fundamentals",
            description=f"Study {gap.skill.name} ({gap.required_proficiency.value} target) to address {gap.classification.value} status.",
            task_type=TaskType.LEARNING if gap.classification != GapClassification.NOT_YET_ASSESSED else TaskType.ASSESSMENT,
            associated_skill_id=gap.skill_id,
            associated_gap_id=gap.id,
            difficulty="Beginner" if gap.classification == GapClassification.NOT_YET_ASSESSED else "Intermediate",
            estimated_duration_hours=hours_per_task,
            learning_objective=f"Understand core concepts of {gap.skill.name} required for {role.title}.",
            practical_exercise=f"Complete structured exercises in {gap.skill.name}.",
            expected_deliverable=f"Documented practice repository or diagnostic score for {gap.skill.name}.",
            completion_criteria=f"Complete all exercises and self-check questions for {gap.skill.name}.",
            recommendation_reason=gap.explanation,
            status=TaskStatus.NOT_STARTED,
            order_index=order_idx,
        )
        order_idx += 1
        db.add(t_learn)
        db.flush()

        # Attach verified resources from SkillResource
        resources = db.query(SkillResource).filter(SkillResource.skill_id == gap.skill_id).all()
        for res in resources:
            db.add(
                RoadmapResource(
                    task_id=t_learn.id,
                    title=res.title,
                    url=res.url,
                    resource_type=res.resource_type,
                )
            )

        # Link prerequisite task dependency if prerequisite skill was scheduled
        prereq_skill_id = prereq_map.get(gap.skill_id)
        if prereq_skill_id and prereq_skill_id in skill_to_last_task:
            db.add(
                TaskDependency(
                    task_id=t_learn.id,
                    prerequisite_task_id=skill_to_last_task[prereq_skill_id].id,
                )
            )

        # Task 2: Applied Project / Practice
        t_proj = RoadmapTask(
            roadmap_id=roadmap.id,
            semester_id=sem.id,
            month_id=month.id,
            week_id=week.id,
            title=f"Build {gap.skill.name} Mini-Project",
            description=f"Apply {gap.skill.name} in a practical {role.title} scenario.",
            task_type=TaskType.PROJECT,
            associated_skill_id=gap.skill_id,
            associated_gap_id=gap.id,
            difficulty="Intermediate",
            estimated_duration_hours=hours_per_task,
            learning_objective=f"Demonstrate applied {gap.skill.name} competency.",
            practical_exercise=f"Implement a small end-to-end module using {gap.skill.name}.",
            expected_deliverable="GitHub repository with README and tests.",
            completion_criteria="Project runs cleanly and is linked to your Phase 1 profile.",
            recommendation_reason=f"Project evidence is required to advance {gap.skill.name} to DEMONSTRATED.",
            status=TaskStatus.NOT_STARTED,
            order_index=order_idx,
        )
        order_idx += 1
        db.add(t_proj)
        db.flush()
        db.add(TaskDependency(task_id=t_proj.id, prerequisite_task_id=t_learn.id))
        skill_to_last_task[gap.skill_id] = t_proj

    db.add(
        RoadmapMilestone(
            roadmap_id=roadmap.id,
            semester_number=start_sem,
            title=f"{role.title} Readiness Milestone",
            description=f"Complete all {len(ordered_gaps)} targeted skill tracks and mini-projects.",
            completion_criteria="100% of Semester tasks completed and submitted for Phase 2 reassessment.",
        )
    )

    snapshot = json.dumps({"role": role.title, "total_tasks": order_idx, "gaps_addressed": len(ordered_gaps)})
    db.add(
        RoadmapVersion(
            roadmap_id=roadmap.id,
            version_number=1,
            generation_reason=reason,
            snapshot=snapshot,
        )
    )

    log_evidence_event(
        db,
        student_id=profile.id,
        event_type="ROADMAP_GENERATED",
        entity_type="Roadmap",
        entity_id=str(roadmap.id),
        summary=f"Generated personalized roadmap for {role.title} ({order_idx} tasks)",
    )
    db.commit()
    db.refresh(roadmap)
    return roadmap


def replan_roadmap(db: Session, profile: StudentProfile, roadmap: Roadmap, reason: str) -> Roadmap:
    """Adapt roadmap while preserving completed tasks and recording version history."""
    prev_version = roadmap.current_version
    new_version = prev_version + 1
    roadmap.current_version = new_version

    completed_count = (
        db.query(RoadmapTask)
        .filter(RoadmapTask.roadmap_id == roadmap.id, RoadmapTask.status == TaskStatus.COMPLETED)
        .count()
    )
    snapshot = json.dumps({"version": new_version, "preserved_completed_tasks": completed_count})
    db.add(
        RoadmapVersion(
            roadmap_id=roadmap.id,
            version_number=new_version,
            generation_reason=reason,
            snapshot=snapshot,
        )
    )
    db.add(
        RoadmapChangeHistory(
            roadmap_id=roadmap.id,
            previous_version=prev_version,
            new_version=new_version,
            change_description=f"{reason} (Preserved {completed_count} completed task(s)).",
        )
    )
    db.commit()
    db.refresh(roadmap)
    return roadmap
