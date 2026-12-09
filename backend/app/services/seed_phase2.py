from sqlalchemy.orm import Session
from app.models.models import ProficiencyLevel
from app.models.phase2_models import (
    CareerRole,
    RoleProfileSource,
    RoleRequiredSkill,
    ScoringRubric,
    SkillCatalog,
    SkillImportance,
    SkillResource,
)


def seed_phase2_data(db: Session) -> None:
    """Idempotently seed scoring rubric, skill catalog, resources, and 6 curated career roles."""
    if not db.query(ScoringRubric).filter(ScoringRubric.version == "v1.0").first():
        db.add(
            ScoringRubric(
                version="v1.0",
                self_reported_weight=0.25,
                project_evidence_weight=0.35,
                assessed_evidence_weight=0.40,
                description=(
                    "Deterministic Phase 2 rubric: DEMONSTRATED requires ASSESSED or PROJECT evidence "
                    "meeting/exceeding expected proficiency. DEVELOPING requires some evidence below "
                    "expected proficiency or SELF_REPORTED only. NOT_YET_ASSESSED when no evidence exists."
                ),
                is_active=True,
            )
        )

    if db.query(CareerRole).count() > 0:
        db.commit()
        return

    skills_data = [
        ("Python", "Programming", "General-purpose programming language for data science, backend, and automation."),
        ("SQL", "Database", "Structured Query Language for relational database querying and modeling."),
        ("Statistics & Probability", "Mathematics", "Foundational statistical inference, distributions, and hypothesis testing."),
        ("Machine Learning", "AI/ML", "Supervised and unsupervised learning algorithms, evaluation, and feature engineering."),
        ("Data Visualization", "Analytics", "Communicating insights with charts, dashboards, and storytelling."),
        ("Pandas & NumPy", "Data Engineering", "Data manipulation, cleaning, and numerical computing in Python."),
        ("Deep Learning", "AI/ML", "Neural networks, PyTorch/TensorFlow, and representation learning."),
        ("TypeScript", "Programming", "Typed superset of JavaScript for scalable frontend and full-stack apps."),
        ("React & Next.js", "Frontend", "Component-based UI development and server-rendered web applications."),
        ("FastAPI / REST APIs", "Backend", "Designing and building high-performance RESTful web services."),
        ("PostgreSQL", "Database", "Relational database design, indexing, migrations, and query optimization."),
        ("Git & Version Control", "DevOps", "Source code management, branching, and collaborative workflows."),
    ]

    catalog: dict[str, SkillCatalog] = {}
    for name, category, desc in skills_data:
        sc = SkillCatalog(name=name, category=category, description=desc)
        db.add(sc)
        db.flush()
        catalog[name] = sc

    # Seed verified documentation/learning resources
    resources = [
        ("Python", "Official Python Tutorial", "https://docs.python.org/3/tutorial/", "Documentation", "Beginner"),
        ("SQL", "PostgreSQL Tutorial", "https://www.postgresql.org/docs/current/tutorial.html", "Documentation", "Beginner"),
        ("Machine Learning", "Scikit-learn User Guide", "https://scikit-learn.org/stable/user_guide.html", "Documentation", "Intermediate"),
        ("Pandas & NumPy", "Pandas Getting Started", "https://pandas.pydata.org/docs/getting_started/index.html", "Documentation", "Beginner"),
        ("TypeScript", "TypeScript Handbook", "https://www.typescriptlang.org/docs/handbook/intro.html", "Documentation", "Beginner"),
        ("React & Next.js", "Next.js Learn", "https://nextjs.org/learn", "Course", "Intermediate"),
        ("FastAPI / REST APIs", "FastAPI Official Tutorial", "https://fastapi.tiangolo.com/tutorial/", "Documentation", "Intermediate"),
    ]
    for skill_name, title, url, rtype, diff in resources:
        db.add(
            SkillResource(
                skill_id=catalog[skill_name].id,
                title=title,
                url=url,
                resource_type=rtype,
                difficulty_level=diff,
            )
        )

    roles_spec = [
        {
            "title": "Data Scientist",
            "industry": "Data & AI",
            "description": "Applies statistical modeling, machine learning, and data analysis to solve complex business problems.",
            "source": "Curated internal baseline (O*NET / industry job-spec synthesis)",
            "reqs": [
                ("Python", ProficiencyLevel.ADVANCED, SkillImportance.CRITICAL, None, "Core language for data science workflows."),
                ("Statistics & Probability", ProficiencyLevel.ADVANCED, SkillImportance.CRITICAL, None, "Required for experimental design and model evaluation."),
                ("SQL", ProficiencyLevel.INTERMEDIATE, SkillImportance.HIGH, None, "Needed to extract and aggregate data from warehouses."),
                ("Pandas & NumPy", ProficiencyLevel.ADVANCED, SkillImportance.HIGH, "Python", "Essential for data cleaning and feature engineering."),
                ("Machine Learning", ProficiencyLevel.ADVANCED, SkillImportance.CRITICAL, "Python", "Core competency for predictive modeling."),
                ("Data Visualization", ProficiencyLevel.INTERMEDIATE, SkillImportance.MEDIUM, None, "Communicates findings to stakeholders."),
            ],
        },
        {
            "title": "Data Analyst",
            "industry": "Business Intelligence",
            "description": "Transforms raw datasets into actionable business insights, dashboards, and reports.",
            "source": "Curated internal baseline (O*NET / industry job-spec synthesis)",
            "reqs": [
                ("SQL", ProficiencyLevel.ADVANCED, SkillImportance.CRITICAL, None, "Primary tool for querying relational data."),
                ("Data Visualization", ProficiencyLevel.ADVANCED, SkillImportance.CRITICAL, None, "Core deliverable for stakeholder reporting."),
                ("Statistics & Probability", ProficiencyLevel.INTERMEDIATE, SkillImportance.HIGH, None, "Supports A/B testing and trend analysis."),
                ("Python", ProficiencyLevel.INTERMEDIATE, SkillImportance.MEDIUM, None, "Automates data cleaning and analysis."),
                ("Pandas & NumPy", ProficiencyLevel.INTERMEDIATE, SkillImportance.MEDIUM, "Python", "Speeds up tabular data manipulation."),
            ],
        },
        {
            "title": "Machine Learning Engineer",
            "industry": "AI Engineering",
            "description": "Designs, trains, deploys, and monitors production machine learning systems.",
            "source": "Curated internal baseline (O*NET / industry job-spec synthesis)",
            "reqs": [
                ("Python", ProficiencyLevel.EXPERT, SkillImportance.CRITICAL, None, "Primary language for ML pipelines and services."),
                ("Machine Learning", ProficiencyLevel.EXPERT, SkillImportance.CRITICAL, "Python", "Core modeling and evaluation expertise."),
                ("Deep Learning", ProficiencyLevel.ADVANCED, SkillImportance.HIGH, "Machine Learning", "Required for neural architectures."),
                ("FastAPI / REST APIs", ProficiencyLevel.INTERMEDIATE, SkillImportance.HIGH, "Python", "Serves models in production."),
                ("Git & Version Control", ProficiencyLevel.INTERMEDIATE, SkillImportance.MEDIUM, None, "Essential for collaborative ML engineering."),
            ],
        },
        {
            "title": "Full Stack Developer",
            "industry": "Software Engineering",
            "description": "Builds end-to-end web applications across frontend interfaces, backend APIs, and databases.",
            "source": "Curated internal baseline (O*NET / industry job-spec synthesis)",
            "reqs": [
                ("TypeScript", ProficiencyLevel.ADVANCED, SkillImportance.CRITICAL, None, "Ensures type-safe frontend and full-stack code."),
                ("React & Next.js", ProficiencyLevel.ADVANCED, SkillImportance.CRITICAL, "TypeScript", "Modern web UI and SSR framework."),
                ("FastAPI / REST APIs", ProficiencyLevel.INTERMEDIATE, SkillImportance.HIGH, None, "Builds scalable backend services."),
                ("PostgreSQL", ProficiencyLevel.INTERMEDIATE, SkillImportance.HIGH, None, "Relational data modeling and persistence."),
                ("Git & Version Control", ProficiencyLevel.INTERMEDIATE, SkillImportance.MEDIUM, None, "Standard team collaboration workflow."),
            ],
        },
        {
            "title": "Backend Developer",
            "industry": "Software Engineering",
            "description": "Architects APIs, business logic, authentication, and scalable database systems.",
            "source": "Curated internal baseline (O*NET / industry job-spec synthesis)",
            "reqs": [
                ("Python", ProficiencyLevel.ADVANCED, SkillImportance.CRITICAL, None, "Core backend programming language."),
                ("FastAPI / REST APIs", ProficiencyLevel.ADVANCED, SkillImportance.CRITICAL, "Python", "Designs secure, high-throughput APIs."),
                ("PostgreSQL", ProficiencyLevel.ADVANCED, SkillImportance.CRITICAL, None, "Database schema design and optimization."),
                ("SQL", ProficiencyLevel.ADVANCED, SkillImportance.HIGH, None, "Complex querying and indexing."),
                ("Git & Version Control", ProficiencyLevel.INTERMEDIATE, SkillImportance.MEDIUM, None, "Version control and CI/CD workflows."),
            ],
        },
        {
            "title": "Frontend Developer",
            "industry": "Software Engineering",
            "description": "Crafts accessible, responsive, high-performance user interfaces for web applications.",
            "source": "Curated internal baseline (O*NET / industry job-spec synthesis)",
            "reqs": [
                ("TypeScript", ProficiencyLevel.ADVANCED, SkillImportance.CRITICAL, None, "Type-safe frontend engineering."),
                ("React & Next.js", ProficiencyLevel.EXPERT, SkillImportance.CRITICAL, "TypeScript", "Core UI architecture and routing."),
                ("Git & Version Control", ProficiencyLevel.INTERMEDIATE, SkillImportance.MEDIUM, None, "Team collaboration and code review."),
            ],
        },
    ]

    for spec in roles_spec:
        role = CareerRole(
            title=spec["title"],
            description=spec["description"],
            industry=spec["industry"],
            review_status="Curated - Pending External Review",
        )
        db.add(role)
        db.flush()
        db.add(
            RoleProfileSource(
                role_id=role.id,
                source_name=spec["source"],
                notes="Initial Phase 2 curated role profile.",
            )
        )
        for skill_name, exp_prof, imp, prereq_name, why in spec["reqs"]:
            db.add(
                RoleRequiredSkill(
                    role_id=role.id,
                    skill_id=catalog[skill_name].id,
                    expected_proficiency=exp_prof,
                    importance=imp,
                    prerequisite_skill_id=catalog[prereq_name].id if prereq_name else None,
                    why_required=why,
                )
            )
    db.commit()
