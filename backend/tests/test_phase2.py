from app.models.models import Evidence, EvidenceSource, ProficiencyLevel, Skill, StudentProfile, StudentSkill, User


def _setup_student(client, email: str):
    reg = client.post("/api/auth/register", json={"email": email, "password": "StrongPass123!"})
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    prof = client.post(
        "/api/profile",
        headers=headers,
        json={
            "full_name": "Test Student",
            "email": email,
            "institution": "MIT",
            "country": "USA",
            "onboarding_completed": True,
        },
    )
    assert prof.status_code == 201
    return headers, prof.json()["id"]


def test_career_roles_and_requirements(client):
    res = client.get("/api/career-roles")
    assert res.status_code == 200
    roles = res.json()
    assert len(roles) >= 6
    ds = next(r for r in roles if r["title"] == "Data Scientist")
    skills_res = client.get(f"/api/career-roles/{ds['id']}/skills")
    assert skills_res.status_code == 200
    assert len(skills_res.json()) >= 5


def test_all_four_classifications_and_reassessment(client, db_session):
    headers, profile_id = _setup_student(client, "gap_student@example.com")
    roles = client.get("/api/career-roles").json()
    ds = next(r for r in roles if r["title"] == "Data Scientist")

    # 1. Self-reported Python (Advanced) -> DEVELOPING (never DEMONSTRATED without verified evidence)
    client.post(
        "/api/skills",
        headers=headers,
        json={"name": "Python", "category": "Programming", "proficiency": "Advanced"},
    )

    # 2. Verified ASSESSED SQL (Advanced) -> DEMONSTRATED (expected Intermediate)
    sql_skill = Skill(name="SQL", category="Database")
    db_session.add(sql_skill)
    db_session.flush()
    from uuid import UUID
    pid = UUID(profile_id)
    db_session.add(
        StudentSkill(
            student_id=pid,
            skill_id=sql_skill.id,
            proficiency=ProficiencyLevel.ADVANCED,
            primary_evidence_source=EvidenceSource.ASSESSED,
        )
    )
    db_session.add(
        Evidence(
            student_id=pid,
            skill_id=sql_skill.id,
            evidence_source=EvidenceSource.ASSESSED,
            description="Passed SQL assessment at Advanced level",
        )
    )

    # 3. Verified ASSESSED Machine Learning (Beginner) -> MISSING (expected Advanced, gap = 3 >= 2)
    ml_skill = Skill(name="Machine Learning", category="AI/ML")
    db_session.add(ml_skill)
    db_session.flush()
    db_session.add(
        StudentSkill(
            student_id=pid,
            skill_id=ml_skill.id,
            proficiency=ProficiencyLevel.BEGINNER,
            primary_evidence_source=EvidenceSource.ASSESSED,
        )
    )
    db_session.add(
        Evidence(
            student_id=pid,
            skill_id=ml_skill.id,
            evidence_source=EvidenceSource.ASSESSED,
            description="Assessed at Beginner level",
        )
    )
    db_session.commit()

    # Run analysis
    analysis_res = client.post(f"/api/skill-gap/analyze/{ds['id']}", headers=headers)
    assert analysis_res.status_code == 201
    data = analysis_res.json()
    by_name = {r["skill_name"]: r for r in data["results"]}

    assert by_name["Python"]["classification"] == "DEVELOPING"
    assert by_name["SQL"]["classification"] == "DEMONSTRATED"
    assert by_name["Machine Learning"]["classification"] == "MISSING"
    assert by_name["Statistics & Probability"]["classification"] == "NOT_YET_ASSESSED"

    # Recommendations & progress tracking
    recs = client.get("/api/skill-gap/recommendations", headers=headers).json()
    assert len(recs) > 0
    prog = client.put(
        f"/api/skill-gap/recommendations/{recs[0]['id']}/progress",
        headers=headers,
        json={"status": "In Progress"},
    )
    assert prog.status_code == 200
    assert prog.json()["status"] == "In Progress"

    # Reassessment preserves historical analysis
    second = client.post(f"/api/skill-gap/analyze/{ds['id']}", headers=headers)
    assert second.status_code == 201
    history = client.get("/api/skill-gap/history", headers=headers).json()
    assert len(history) == 2


def test_career_comparison_and_isolation(client):
    headers_a, _ = _setup_student(client, "comp_a@example.com")
    headers_b, _ = _setup_student(client, "comp_b@example.com")
    roles = client.get("/api/career-roles").json()
    r1, r2 = roles[0]["id"], roles[1]["id"]

    comp = client.post("/api/skill-gap/compare", headers=headers_a, json={"role_ids": [r1, r2]})
    assert comp.status_code == 200
    assert len(comp.json()["comparisons"]) == 2

    latest_a = client.get("/api/skill-gap/latest", headers=headers_a).json()
    # Student B cannot access Student A's analysis
    assert client.get(f"/api/skill-gap/{latest_a['id']}", headers=headers_b).status_code == 404


def test_admin_authorization_for_career_roles(client, db_session):
    headers_student, _ = _setup_student(client, "norm_student@example.com")
    # Ordinary student forbidden
    res = client.post(
        "/api/career-roles",
        headers=headers_student,
        json={"title": "AI Architect", "description": "Designs AI systems", "industry": "Tech"},
    )
    assert res.status_code == 403

    # Promote user to admin
    user = db_session.query(User).filter(User.email == "norm_student@example.com").first()
    user.is_admin = True
    db_session.commit()

    res_ok = client.post(
        "/api/career-roles",
        headers=headers_student,
        json={"title": "AI Architect", "description": "Designs AI systems", "industry": "Tech"},
    )
    assert res_ok.status_code == 201
