from sqlalchemy.orm import Session
from app.models.models import Project, StudentProfile
from app.models.phase2_models import CareerRole, SkillGapAnalysis
from app.models.phase5_models import (
    PlanTaskStatus,
    ProjectMilestone,
    ProjectPlan,
    ProjectTask,
    ProjectTemplate,
    RepositoryAnalysis,
)

PROJECT_TEMPLATES_SEED = [
    {
        "title": "AI-Powered Student Career Recommendation System",
        "category": "Artificial Intelligence",
        "difficulty": "Intermediate",
        "description": "Build a full-stack career recommendation engine that matches student skills and academic profiles to industry roles.",
        "problem_statement": "Students often struggle to identify which career paths align with their current coursework and technical skills.",
        "real_world_use_case": "University career centers and ed-tech platforms guiding students toward high-fit roles.",
        "target_roles": "Data Scientist,Machine Learning Engineer,Full Stack Developer",
        "required_skills": "Python,SQL,REST APIs",
        "skills_developed": "Machine Learning,FastAPI,Data Modeling,React",
        "technology_stack": "Python,FastAPI,PostgreSQL,Next.js,Scikit-learn",
        "prerequisites": "Python Fundamentals,Basic SQL",
        "estimated_duration_weeks": 4,
        "expected_deliverables": "Trained matching model, FastAPI backend, interactive recommendation UI, README with architecture diagram.",
        "suggested_features": "Skill-gap scoring, role comparison, explainable match reasons, saved career bookmarks.",
    },
    {
        "title": "Customer Churn Prediction & Explainability Pipeline",
        "category": "Machine Learning",
        "difficulty": "Intermediate",
        "description": "End-to-end ML pipeline predicting customer churn with feature importance and a monitoring dashboard.",
        "problem_statement": "Subscription businesses lose revenue when at-risk customers are not identified early.",
        "real_world_use_case": "SaaS retention teams prioritizing proactive outreach.",
        "target_roles": "Data Scientist,Machine Learning Engineer,Data Analyst",
        "required_skills": "Python,Pandas,NumPy,Statistics",
        "skills_developed": "Scikit-learn,Feature Engineering,Model Evaluation,Data Visualization",
        "technology_stack": "Python,Pandas,Scikit-learn,FastAPI,Recharts",
        "prerequisites": "Python,Pandas,NumPy",
        "estimated_duration_weeks": 3,
        "expected_deliverables": "Cleaned dataset pipeline, trained classifier with ROC-AUC report, prediction API.",
        "suggested_features": "SHAP/feature importance view, threshold tuning, batch CSV scoring.",
    },
    {
        "title": "Scalable Task & Workflow REST API with RBAC",
        "category": "Backend Development",
        "difficulty": "Beginner",
        "description": "Design and build a production-grade REST API with JWT authentication, role-based access control, and automated tests.",
        "problem_statement": "Engineering teams need secure, well-documented backend services with strict tenant isolation.",
        "real_world_use_case": "Internal operations portals and SaaS multi-tenant backends.",
        "target_roles": "Backend Developer,Full Stack Developer,Software Engineer",
        "required_skills": "Python,SQL,Git",
        "skills_developed": "FastAPI,PostgreSQL,JWT Authentication,Pytest",
        "technology_stack": "Python,FastAPI,SQLAlchemy,PostgreSQL,Pytest",
        "prerequisites": "Python Fundamentals,Basic HTTP",
        "estimated_duration_weeks": 3,
        "expected_deliverables": "OpenAPI-documented REST API, Alembic migrations, >80% pytest coverage.",
        "suggested_features": "Role-based permissions, pagination, rate limiting, audit logs.",
    },
    {
        "title": "Real-Time Analytics & Portfolio Dashboard",
        "category": "Full Stack Development",
        "difficulty": "Intermediate",
        "description": "Responsive SaaS dashboard visualizing project metrics, time-series trends, and user activity.",
        "problem_statement": "Decision-makers need clear, interactive visualizations rather than raw database tables.",
        "real_world_use_case": "Product analytics and developer productivity dashboards.",
        "target_roles": "Frontend Developer,Full Stack Developer",
        "required_skills": "TypeScript,React,HTML/CSS",
        "skills_developed": "Next.js,Tailwind CSS,Recharts,API Integration",
        "technology_stack": "Next.js,React,TypeScript,Tailwind CSS,Recharts",
        "prerequisites": "JavaScript/TypeScript Basics,React Fundamentals",
        "estimated_duration_weeks": 3,
        "expected_deliverables": "Responsive multi-page Next.js app, reusable chart components, clean state management.",
        "suggested_features": "Dark/light theme, CSV export, date-range filtering.",
    },
    {
        "title": "Containerized CI/CD Microservice Deployment",
        "category": "DevOps",
        "difficulty": "Advanced",
        "description": "Containerize a multi-service web app with Docker, automated GitHub Actions CI/CD, and health-check monitoring.",
        "problem_statement": "Manual deployments cause environment drift and downtime.",
        "real_world_use_case": "Automated cloud delivery pipelines for modern engineering teams.",
        "target_roles": "DevOps Engineer,Cloud Engineer,Backend Developer",
        "required_skills": "Linux,Git,Docker",
        "skills_developed": "Docker Compose,GitHub Actions,CI/CD,Cloud Deployment",
        "technology_stack": "Docker,GitHub Actions,Nginx,Python,PostgreSQL",
        "prerequisites": "Git,Linux CLI,Basic Networking",
        "estimated_duration_weeks": 4,
        "expected_deliverables": "Multi-stage Dockerfile, CI workflow YAML, deployment runbook.",
        "suggested_features": "Automated test gate, zero-downtime health checks, secret scanning.",
    },
]


def seed_project_templates(db: Session) -> None:
    existing = db.query(ProjectTemplate).count()
    if existing > 0:
        return
    for item in PROJECT_TEMPLATES_SEED:
        db.add(ProjectTemplate(**item))
    db.commit()


def recommend_projects(
    db: Session,
    profile: StudentProfile,
    category: str | None = None,
    difficulty: str | None = None,
    max_weeks: int | None = None,
    technology: str | None = None,
) -> list[dict]:
    """Deterministic project matching & scoring using Phase 1 & Phase 2 data."""
    seed_project_templates(db)
    templates = db.query(ProjectTemplate).all()

    student_skills = {ss.skill.name.lower() for ss in profile.student_skills}
    interests = {ci.value.lower() for ci in profile.career_interests}

    latest_gap = (
        db.query(SkillGapAnalysis)
        .filter(SkillGapAnalysis.student_id == profile.id)
        .order_by(SkillGapAnalysis.created_at.desc())
        .first()
    )
    target_role_title = ""
    missing_skills: set[str] = set()
    developing_skills: set[str] = set()
    if latest_gap:
        role = db.query(CareerRole).filter(CareerRole.id == latest_gap.career_role_id).first()
        if role:
            target_role_title = role.title.lower()
        for item in latest_gap.results:
            if not item.skill:
                continue
            if item.classification.value == "Missing":
                missing_skills.add(item.skill.name.lower())
            elif item.classification.value == "Developing":
                developing_skills.add(item.skill.name.lower())

    results = []
    for tpl in templates:
        if category and tpl.category.lower() != category.lower():
            continue
        if difficulty and tpl.difficulty.lower() != difficulty.lower():
            continue
        if max_weeks and tpl.estimated_duration_weeks > max_weeks:
            continue
        if technology and technology.lower() not in tpl.technology_stack.lower():
            continue

        req_skills = [s.strip() for s in tpl.required_skills.split(",") if s.strip()]
        dev_skills = [s.strip() for s in tpl.skills_developed.split(",") if s.strip()]
        roles = [r.strip().lower() for r in tpl.target_roles.split(",") if r.strip()]

        used_existing = [s for s in req_skills if s.lower() in student_skills]
        addressed_gaps = [
            s for s in dev_skills if s.lower() in missing_skills or s.lower() in developing_skills
        ]

        score = 50.0
        if target_role_title and target_role_title in roles:
            score += 20.0
        if tpl.category.lower() in interests:
            score += 10.0
        score += min(len(used_existing) * 5.0, 10.0)
        score += min(len(addressed_gaps) * 5.0, 10.0)
        score = min(round(score, 1), 100.0)

        prereqs_met = len(used_existing) >= max(1, len(req_skills) // 2)
        explanation = (
            f"Matches {len(used_existing)}/{len(req_skills)} required skills"
            + (f" and addresses {len(addressed_gaps)} skill gap(s)" if addressed_gaps else "")
            + (f" for your target role." if target_role_title in roles else ".")
        )

        results.append(
            {
                "project_template_id": str(tpl.id),
                "title": tpl.title,
                "category": tpl.category,
                "difficulty": tpl.difficulty,
                "description": tpl.description,
                "problem_statement": tpl.problem_statement,
                "real_world_use_case": tpl.real_world_use_case,
                "required_skills": req_skills,
                "skills_developed": dev_skills,
                "technology_stack": [t.strip() for t in tpl.technology_stack.split(",") if t.strip()],
                "prerequisites": [p.strip() for p in tpl.prerequisites.split(",") if p.strip()],
                "estimated_duration_weeks": tpl.estimated_duration_weeks,
                "expected_deliverables": tpl.expected_deliverables,
                "suggested_features": tpl.suggested_features,
                "matching_score": score,
                "matching_explanation": explanation,
                "associated_skill_gaps": addressed_gaps,
                "existing_skills_used": used_existing,
                "prerequisites_met": prereqs_met,
            }
        )

    results.sort(key=lambda x: x["matching_score"], reverse=True)
    return results


def generate_project_plan(db: Session, profile: StudentProfile, project: Project) -> ProjectPlan:
    """Generate a structured milestone-based development plan for a project."""
    existing_plan = (
        db.query(ProjectPlan)
        .filter(ProjectPlan.project_id == project.id, ProjectPlan.student_id == profile.id)
        .first()
    )
    if existing_plan:
        return existing_plan

    techs = ", ".join(t.technology_name for t in project.technologies) or "Python, Git"
    plan = ProjectPlan(student_id=profile.id, project_id=project.id, status="Active", progress=0)
    db.add(plan)
    db.flush()

    milestone_specs = [
        ("Requirement Analysis & Architecture", "Define problem scope, user stories, and system architecture.", "System Design", 3),
        ("Core Backend & Data Modeling", "Implement database schema, core business logic, and REST endpoints.", "Backend, SQL", 5),
        ("Frontend UI & Integration", "Build responsive UI components and connect to backend APIs.", "Frontend, API Integration", 5),
        ("Testing, Documentation & Polish", "Write automated tests, complete README, and verify edge cases.", "Testing, Documentation", 4),
    ]

    for idx, (title, desc, skills, days) in enumerate(milestone_specs, start=1):
        ms = ProjectMilestone(
            plan_id=plan.id,
            order_index=idx,
            title=title,
            description=desc,
            required_skills=skills,
            technologies=techs,
            dependencies=f"Milestone {idx - 1}" if idx > 1 else "None",
            estimated_duration_days=days,
            expected_deliverables=f"Completed {title.lower()} artifacts committed to repository.",
            completion_criteria=f"All tasks in {title} verified and documented.",
            is_completed=False,
        )
        db.add(ms)
        db.flush()
        db.add(
            ProjectTask(
                milestone_id=ms.id,
                title=f"Complete {title}",
                description=desc,
                status=PlanTaskStatus.NOT_STARTED,
            )
        )

    db.commit()
    db.refresh(plan)
    return plan


def answer_project_question(
    db: Session,
    profile: StudentProfile,
    project: Project,
    question: str,
    analysis: RepositoryAnalysis | None = None,
) -> str:
    """Grounded AI Project Improvement Assistant."""
    q_lower = question.lower()
    techs = ", ".join(t.technology_name for t in project.technologies) or "Not specified"

    if analysis:
        findings_text = "\n".join(
            f"- [{f.severity.value}] {f.title}: {f.recommendation}"
            for f in analysis.findings[:5]
        )
        return (
            f"Based on the static inspection of your repository ({analysis.readme_score}/100 README score, "
            f"{analysis.structure_score}/100 structure score):\n"
            f"{findings_text or 'No critical issues found in the inspected files.'}\n\n"
            f"Note: Only the inspected files were analyzed; tests were not executed."
        )

    if "readme" in q_lower:
        return (
            f"For '{project.title}' ({techs}), ensure your README includes: "
            "1) Problem statement, 2) Architecture overview, 3) Local setup & environment variables, "
            "4) Usage examples/screenshots, and 5) Testing instructions."
        )

    return (
        f"For '{project.title}' using {techs}: focus on clean module separation, "
        "adding unit/integration tests, and documenting your design decisions in README.md. "
        "Connect a GitHub repository to run a static inspection for file-specific recommendations."
    )
