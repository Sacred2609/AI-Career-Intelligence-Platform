def register_and_login(client, email: str, password: str = "StrongPass123!"):
    reg = client.post("/api/auth/register", json={"email": email, "password": password})
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def create_student_profile(client, headers, email: str, full_name: str = "Alice Student"):
    res = client.post(
        "/api/profile",
        headers=headers,
        json={
            "full_name": full_name,
            "email": email,
            "institution": "MIT",
            "country": "USA",
            "onboarding_completed": True,
        },
    )
    assert res.status_code == 201
    return res.json()


def test_auth_register_login_and_protected_route(client):
    # Unauthenticated access should fail
    assert client.get("/api/auth/me").status_code == 401

    headers = register_and_login(client, "alice@example.com")
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "alice@example.com"

    # Login with valid credentials
    login_res = client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "StrongPass123!"},
    )
    assert login_res.status_code == 200
    assert "access_token" in login_res.json()


def test_profile_crud_and_academic_details(client):
    headers = register_and_login(client, "bob@example.com")
    profile = create_student_profile(client, headers, "bob@example.com", "Bob Builder")
    assert profile["completion"]["percentage"] > 0

    # Update profile
    upd = client.put("/api/profile", headers=headers, json={"full_name": "Bob Updated"})
    assert upd.status_code == 200
    assert upd.json()["full_name"] == "Bob Updated"

    # Academic details
    acad = client.put(
        "/api/profile/academic",
        headers=headers,
        json={
            "institution": "MIT",
            "degree": "B.Tech",
            "branch": "Computer Science",
            "current_year": 3,
            "current_semester": 6,
            "expected_graduation_year": 2027,
        },
    )
    assert acad.status_code == 200
    assert acad.json()["branch"] == "Computer Science"

    # Delete profile
    del_res = client.delete("/api/profile", headers=headers)
    assert del_res.status_code == 204
    assert client.get("/api/profile", headers=headers).status_code == 404


def test_skills_evidence_and_timestamps(client):
    headers = register_and_login(client, "carol@example.com")
    create_student_profile(client, headers, "carol@example.com", "Carol")

    skill_res = client.post(
        "/api/skills",
        headers=headers,
        json={"name": "Python", "category": "Programming", "proficiency": "Advanced"},
    )
    assert skill_res.status_code == 201
    skill_data = skill_res.json()
    assert skill_data["primary_evidence_source"] == "SELF_REPORTED"
    assert skill_data["updated_at"] is not None

    # Evidence record should be created automatically
    ev_res = client.get("/api/evidence", headers=headers)
    assert ev_res.status_code == 200
    events = ev_res.json()
    assert len(events) == 1
    assert events[0]["evidence_source"] == "SELF_REPORTED"
    assert events[0]["skill_name"] == "Python"

    # Update skill
    upd_res = client.put(
        f"/api/skills/{skill_data['id']}",
        headers=headers,
        json={"proficiency": "Expert"},
    )
    assert upd_res.status_code == 200
    assert upd_res.json()["proficiency"] == "Expert"

    # Delete skill
    assert client.delete(f"/api/skills/{skill_data['id']}", headers=headers).status_code == 204


def test_projects_certifications_achievements_and_preferences(client):
    headers = register_and_login(client, "dave@example.com")
    create_student_profile(client, headers, "dave@example.com", "Dave")

    proj = client.post(
        "/api/projects",
        headers=headers,
        json={
            "title": "Career AI",
            "description": "Student intelligence platform",
            "technologies": ["Next.js", "FastAPI"],
            "completion_status": "In Progress",
        },
    )
    assert proj.status_code == 201
    assert proj.json()["technologies"] == ["Next.js", "FastAPI"]

    cert = client.post(
        "/api/certifications",
        headers=headers,
        json={
            "name": "AWS Cloud Practitioner",
            "issuing_organization": "AWS",
            "issue_date": "2026-01-15",
        },
    )
    assert cert.status_code == 201

    ach = client.post(
        "/api/achievements",
        headers=headers,
        json={
            "title": "Hackathon Winner",
            "description": "1st place in AI track",
            "achieved_date": "2026-02-10",
        },
    )
    assert ach.status_code == 201

    pref = client.put(
        "/api/career-preferences",
        headers=headers,
        json={
            "preferred_domains": ["AI/ML"],
            "target_roles": ["ML Engineer"],
            "preferred_industries": ["Tech"],
            "short_term_goals": ["Build 2 ML projects"],
            "long_term_goals": ["Lead AI team"],
            "learning_preferences": ["Hands-on Projects"],
        },
    )
    assert pref.status_code == 200
    assert pref.json()["target_roles"] == ["ML Engineer"]


def test_student_level_data_isolation(client):
    headers_a = register_and_login(client, "student_a@example.com")
    create_student_profile(client, headers_a, "student_a@example.com", "Student A")
    skill_a = client.post(
        "/api/skills",
        headers=headers_a,
        json={"name": "Rust", "category": "Systems", "proficiency": "Intermediate"},
    ).json()

    headers_b = register_and_login(client, "student_b@example.com")
    create_student_profile(client, headers_b, "student_b@example.com", "Student B")

    # Student B cannot see or modify Student A's skill
    assert client.get("/api/skills", headers=headers_b).json() == []
    assert (
        client.put(
            f"/api/skills/{skill_a['id']}",
            headers=headers_b,
            json={"proficiency": "Expert"},
        ).status_code
        == 404
    )
    assert client.delete(f"/api/skills/{skill_a['id']}", headers=headers_b).status_code == 404
