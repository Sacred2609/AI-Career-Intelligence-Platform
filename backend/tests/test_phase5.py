from app.models.phase5_models import GitHubRepository


def _setup_student(client, email: str):
    reg = client.post("/api/auth/register", json={"email": email, "password": "StrongPass123!"})
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    prof = client.post(
        "/api/profile",
        headers=headers,
        json={
            "full_name": "Phase5 Student",
            "email": email,
            "institution": "MIT",
            "country": "USA",
            "onboarding_completed": True,
        },
    )
    assert prof.status_code == 201
    return headers, prof.json()["id"]


def test_project_recommendations_and_templates(client):
    headers, _ = _setup_student(client, "p5_rec@example.com")
    client.post(
        "/api/skills",
        headers=headers,
        json={"name": "Python", "category": "Programming", "proficiency": "Intermediate"},
    )
    res = client.get("/api/projects/recommendations", headers=headers)
    assert res.status_code == 200
    recs = res.json()
    assert len(recs) >= 3
    assert "matching_score" in recs[0]
    assert "matching_explanation" in recs[0]

    # Filter by category
    filtered = client.get("/api/projects/recommendations?category=DevOps", headers=headers)
    assert filtered.status_code == 200
    assert all(r["category"] == "DevOps" for r in filtered.json())

    # With Phase 2 SkillGapAnalysis present
    roles = client.get("/api/career-roles").json()
    ds = next(r for r in roles if r["title"] == "Data Scientist")
    gap_res = client.post(
        "/api/skill-gap/analyze",
        headers=headers,
        json={"career_role_id": ds["id"]},
    )
    assert gap_res.status_code in (200, 201)
    ai_recs = client.get(
        "/api/projects/recommendations?category=Artificial%20Intelligence",
        headers=headers,
    )
    assert ai_recs.status_code == 200
    assert len(ai_recs.json()) >= 1


def test_project_plan_and_milestone_progress(client):
    headers, _ = _setup_student(client, "p5_plan@example.com")
    proj = client.post(
        "/api/projects",
        headers=headers,
        json={
            "title": "AI Career Recommender",
            "description": "Matches students to roles",
            "technologies": ["Python", "FastAPI"],
            "completion_status": "In Progress",
        },
    ).json()

    plan_res = client.post(f"/api/projects/{proj['id']}/generate-plan", headers=headers)
    assert plan_res.status_code == 200
    plan = plan_res.json()
    assert len(plan["milestones"]) == 4
    ms_id = plan["milestones"][0]["id"]

    prog_res = client.put(
        f"/api/projects/milestones/{ms_id}/progress",
        headers=headers,
        json={"is_completed": True, "notes": "Completed architecture diagram"},
    )
    assert prog_res.status_code == 200
    assert prog_res.json()["is_completed"] is True
    assert prog_res.json()["plan_progress"] == 25


def test_github_connect_disconnect_and_static_analysis(client, db_session):
    headers, profile_id = _setup_student(client, "p5_gh@example.com")

    conn_res = client.get("/api/github/connect", headers=headers)
    assert conn_res.status_code == 200
    assert "github.com/login/oauth/authorize" in conn_res.json()["authorize_url"]

    status_res = client.get("/api/github/status", headers=headers)
    assert status_res.status_code == 200
    assert status_res.json()["connected"] is False

    # Seed a controlled repository for static analysis
    repo = GitHubRepository(
        student_id=profile_id,
        github_repository_id="123456",
        repository_name="career-ai",
        full_name="student/career-ai",
        repository_url="https://github.com/student/career-ai",
        description="Test repo",
        primary_language="Python",
        visibility="public",
    )
    db_session.add(repo)
    db_session.commit()
    db_session.refresh(repo)

    # Analyze with controlled files (including .env which must be filtered out)
    analyze_res = client.post(
        f"/api/github/repositories/{repo.id}/analyze",
        headers=headers,
        json={
            "files": {
                "README.md": "# Career AI\n## Installation\npip install -r requirements.txt\n## Usage\nRun uvicorn\n## Tech Stack\nPython, FastAPI",
                "app/main.py": "from fastapi import FastAPI\napp = FastAPI()\n",
                "tests/test_app.py": "def test_ok():\n    assert True\n",
                ".env": "SECRET_KEY=supersecret",
                ".gitignore": "__pycache__/\n.env\n",
            }
        },
    )
    assert analyze_res.status_code == 200
    data = analyze_res.json()
    assert ".env" not in data["files_inspected"]
    assert "README.md" in data["files_inspected"]
    assert data["readme_score"] == 100
    assert data["structure_score"] == 100
    assert data["tests_detected"] is True
    assert "not executed" in data["analysis_summary"].lower()

    disc_res = client.delete("/api/github/disconnect", headers=headers)
    assert disc_res.status_code == 200
    assert disc_res.json()["status"] == "Disconnected"


def test_project_evidence_and_isolation(client):
    headers1, _ = _setup_student(client, "p5_iso1@example.com")
    headers2, _ = _setup_student(client, "p5_iso2@example.com")

    proj = client.post(
        "/api/projects",
        headers=headers1,
        json={
            "title": "Isolated Project",
            "description": "Test",
            "technologies": ["Python"],
            "completion_status": "Completed",
        },
    ).json()

    ev_res = client.post(
        f"/api/projects/{proj['id']}/evidence",
        headers=headers1,
        json={
            "skill_name": "FastAPI",
            "description": "Built REST API with 4 endpoints and pytest coverage.",
        },
    )
    assert ev_res.status_code == 201
    assert ev_res.json()["source"] == "Project"

    # Student 2 cannot access Student 1's project
    iso_res = client.get(f"/api/projects/{proj['id']}", headers=headers2)
    assert iso_res.status_code == 404
