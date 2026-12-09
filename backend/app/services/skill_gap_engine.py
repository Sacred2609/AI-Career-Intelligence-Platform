import json
from typing import Optional
from uuid import UUID
from sqlalchemy.orm import Session
from app.models.models import Evidence, EvidenceSource, ProficiencyLevel, StudentProfile, StudentSkill
from app.models.phase2_models import (
    CareerRole,
    GapClassification,
    GapPriority,
    RoleRequiredSkill,
    ScoringRubric,
    SkillGapAnalysis,
    SkillGapResult,
    SkillImportance,
    SkillRecommendation,
    SkillResource,
)
from app.services.evidence_service import log_evidence_event

PROFICIENCY_RANK = {
    ProficiencyLevel.BEGINNER: 1,
    ProficiencyLevel.ELEMENTARY: 2,
    ProficiencyLevel.INTERMEDIATE: 3,
    ProficiencyLevel.ADVANCED: 4,
    ProficiencyLevel.EXPERT: 5,
}

VERIFIED_SOURCES = {EvidenceSource.ASSESSED, EvidenceSource.PROJECT, EvidenceSource.CERTIFICATION}


def _classify_skill(
    expected: ProficiencyLevel,
    student_skill: Optional[StudentSkill],
    evidences: list[Evidence],
) -> tuple[GapClassification, Optional[ProficiencyLevel], Optional[str], str]:
    if not student_skill and not evidences:
        return (
            GapClassification.NOT_YET_ASSESSED,
            None,
            None,
            "No evidence or self-reported skill found in your Phase 1 profile. Complete an assessment or add project evidence to establish proficiency.",
        )

    supported_prof = student_skill.proficiency if student_skill else None
    sources = {e.evidence_source for e in evidences}
    if student_skill:
        sources.add(student_skill.primary_evidence_source)

    has_verified = bool(sources & VERIFIED_SOURCES)
    primary_source = (
        EvidenceSource.ASSESSED.value
        if EvidenceSource.ASSESSED in sources
        else EvidenceSource.PROJECT.value
        if EvidenceSource.PROJECT in sources
        else EvidenceSource.CERTIFICATION.value
        if EvidenceSource.CERTIFICATION in sources
        else EvidenceSource.SELF_REPORTED.value
    )

    if not has_verified:
        return (
            GapClassification.DEVELOPING,
            supported_prof,
            primary_source,
            f"Self-reported at {supported_prof.value if supported_prof else 'Unknown'} level. Self-reported skills are never treated as DEMONSTRATED without project or assessment evidence.",
        )

    exp_rank = PROFICIENCY_RANK[expected]
    sup_rank = PROFICIENCY_RANK.get(supported_prof, 1) if supported_prof else 1

    if sup_rank >= exp_rank:
        return (
            GapClassification.DEMONSTRATED,
            supported_prof,
            primary_source,
            f"Verified via {primary_source} evidence at {supported_prof.value} level, meeting expected {expected.value} proficiency.",
        )

    if EvidenceSource.ASSESSED in sources and (exp_rank - sup_rank) >= 2:
        return (
            GapClassification.MISSING,
            supported_prof,
            primary_source,
            f"Assessed at {supported_prof.value} level, which is {exp_rank - sup_rank} levels below the required {expected.value} proficiency.",
        )

    return (
        GapClassification.DEVELOPING,
        supported_prof,
        primary_source,
        f"Supported by {primary_source} evidence at {supported_prof.value} level, below the required {expected.value} proficiency.",
    )


def _compute_priority(
    classification: GapClassification,
    importance: SkillImportance,
    expected: ProficiencyLevel,
    supported: Optional[ProficiencyLevel],
    has_unmet_prereq: bool,
) -> tuple[GapPriority, str]:
    if classification == GapClassification.DEMONSTRATED:
        return (GapPriority.LOW, "Skill is already demonstrated at or above the required proficiency.")

    gap = (
        PROFICIENCY_RANK[expected] - PROFICIENCY_RANK[supported]
        if supported
        else PROFICIENCY_RANK[expected]
    )

    if importance == SkillImportance.CRITICAL and (has_unmet_prereq or gap >= 2 or classification == GapClassification.MISSING):
        return (
            GapPriority.CRITICAL,
            f"Critical role requirement with {'unmet prerequisite and ' if has_unmet_prereq else ''}proficiency gap of {gap} level(s).",
        )
    if importance in (SkillImportance.CRITICAL, SkillImportance.HIGH) and (gap >= 1 or classification == GapClassification.NOT_YET_ASSESSED):
        return (
            GapPriority.HIGH,
            f"{importance.value} importance skill requiring {'assessment' if classification == GapClassification.NOT_YET_ASSESSED else f'improvement ({gap} level gap)'}.",
        )
    if importance == SkillImportance.MEDIUM:
        return (GapPriority.MEDIUM, "Medium importance skill for this role.")
    return (GapPriority.LOW, "Low importance skill for this role.")


def run_skill_gap_analysis(
    db: Session,
    profile: StudentProfile,
    role: CareerRole,
) -> SkillGapAnalysis:
    rubric = db.query(ScoringRubric).filter(ScoringRubric.is_active == True).first()
    rubric_version = rubric.version if rubric else "v1.0"

    # Load student's Phase 1 skills & evidence keyed by lowercase skill name
    student_skills_by_name: dict[str, StudentSkill] = {
        ss.skill.name.lower(): ss for ss in profile.student_skills
    }
    evidences_by_name: dict[str, list[Evidence]] = {}
    for ev in profile.evidence_records:
        evidences_by_name.setdefault(ev.skill.name.lower(), []).append(ev)

    required_skills: list[RoleRequiredSkill] = role.required_skills
    analysis = SkillGapAnalysis(
        student_id=profile.id,
        career_role_id=role.id,
        rubric_version=rubric_version,
        analysis_summary=f"Skill gap analysis for {role.title} using rubric {rubric_version}.",
    )
    db.add(analysis)
    db.flush()

    # First pass: classify all skills so we know prerequisite statuses
    classifications: dict[UUID, GapClassification] = {}
    interim: list[tuple[RoleRequiredSkill, GapClassification, Optional[ProficiencyLevel], Optional[str], str, list[Evidence]]] = []

    for req in required_skills:
        key = req.skill.name.lower()
        ss = student_skills_by_name.get(key)
        evs = evidences_by_name.get(key, [])
        cls, sup_prof, ev_src, exp_text = _classify_skill(req.expected_proficiency, ss, evs)
        classifications[req.skill_id] = cls
        interim.append((req, cls, sup_prof, ev_src, exp_text, evs))

    # Second pass: compute priority & recommendations
    for req, cls, sup_prof, ev_src, exp_text, evs in interim:
        has_unmet_prereq = bool(
            req.prerequisite_skill_id
            and classifications.get(req.prerequisite_skill_id) != GapClassification.DEMONSTRATED
        )
        priority, prio_exp = _compute_priority(
            cls, req.importance, req.expected_proficiency, sup_prof, has_unmet_prereq
        )

        snapshot = json.dumps(
            {
                "evidence_count": len(evs),
                "sources": list({e.evidence_source.value for e in evs}),
                "self_reported": sup_prof.value if sup_prof else None,
            }
        )

        gap_result = SkillGapResult(
            analysis_id=analysis.id,
            skill_id=req.skill_id,
            classification=cls,
            required_proficiency=req.expected_proficiency,
            supported_proficiency=sup_prof,
            evidence_source=ev_src,
            importance=req.importance,
            priority=priority,
            explanation=exp_text,
            priority_explanation=prio_exp,
            evidence_snapshot=snapshot,
        )
        db.add(gap_result)
        db.flush()

        # Generate deterministic recommendations for non-demonstrated skills
        if cls != GapClassification.DEMONSTRATED:
            resources = db.query(SkillResource).filter(SkillResource.skill_id == req.skill_id).all()
            res = resources[0] if resources else None
            if cls == GapClassification.NOT_YET_ASSESSED:
                rec_text = f"Establish baseline competency in {req.skill.name} via a diagnostic assessment or a documented project."
                outcome = f"Establishes verified evidence for {req.skill.name}."
                diff = "Beginner"
            elif has_unmet_prereq and req.prerequisite_skill:
                rec_text = f"First strengthen prerequisite '{req.prerequisite_skill.name}', then practice {req.skill.name} fundamentals."
                outcome = f"Prepares you for {req.expected_proficiency.value} {req.skill.name}."
                diff = "Beginner"
            else:
                rec_text = f"Build a targeted mini-project applying {req.skill.name} toward {role.title} workflows."
                outcome = f"Advances {req.skill.name} toward {req.expected_proficiency.value} proficiency."
                diff = "Intermediate"

            db.add(
                SkillRecommendation(
                    gap_result_id=gap_result.id,
                    recommendation=rec_text,
                    resource_title=res.title if res else None,
                    resource_url=res.url if res else None,
                    difficulty=res.difficulty_level if res else diff,
                    expected_outcome=outcome,
                )
            )

    log_evidence_event(
        db,
        student_id=profile.id,
        event_type="SKILL_GAP_ANALYZED",
        entity_type="SkillGapAnalysis",
        entity_id=str(analysis.id),
        summary=f"Ran skill gap analysis for {role.title} (rubric {rubric_version})",
    )
    db.commit()
    db.refresh(analysis)
    return analysis
