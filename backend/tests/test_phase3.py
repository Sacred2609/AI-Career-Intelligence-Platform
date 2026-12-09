import pytest


def _setup_student(client, email: str):
    reg = client.post("/api/auth/register", json={"email": email, "password": "StrongPass123!"})
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    prof = client.post(
        "/api/profile",
        headers=headers,
        json={
            "full_name": "Roadmap Student",
            "email": email,
            "institution": "Stanford",
            "country": "USA",
            "degree": "B.Tech",
            "branch": "Computer Science",
            "current_year": 2,
            "current_semester": 4,
            "expected_graduation": "2028",
            "onboarding_completed": True,
        },
    )
    assert prof.status_code == 201
    return headers, prof.json()["id"]


def test_career_path_suggestions(client):
    headers, _ = _setup_student(client, "suggest@example.com")
    client.post(
        "/api/skills",
        headers=headers,
        json={"name": "Python", "category": "Programming", "proficiency": "Intermediate"},
    )
    res = client.get("/api/roadmap/suggestions", headers=headers)
    assert res.status_code == 200
    suggestions = res.json()
    assert len(suggestions) >= 1
    first = suggestions[0]
    assert "role_id" in first
    assert "career_title" in first
    assert "suitability_reason" in first
    assert "existing_skills" in first
    assert "skills_to_develop" in first


def test_roadmap_generation_structure_and_dependencies(client):
    headers, _ = _setup_student(client, "gen@example.com")
    roles = client.get("/api/career-roles").json()
    ds = next(r for r in roles if r["title"] == "Data Scientist")

    gen_res = client.post(
        "/api/roadmap/generate",
        headers=headers,
        json={"career_role_id": ds["id"], "reason": "Initial test generation"},
    )
    assert gen_res.status_code == 201
    rm = gen_res.json()
    rm_id = rm["id"]
    assert rm["role_title"] == "Data Scientist"
    assert rm["current_version"] == 1
    assert len(rm["semesters"]) >= 1
    assert rm["progress"]["total_tasks"] >= 1

    # Check structure endpoints
    sem_res = client.get(f"/api/roadmap/{rm_id}/semesters", headers=headers)
    assert sem_res.status_code == 200
    assert len(sem_res.json()) >= 1

    month_res = client.get(f"/api/roadmap/{rm_id}/months", headers=headers)
    assert month_res.status_code == 200
    assert len(month_res.json()) >= 1

    week_res = client.get(f"/api/roadmap/{rm_id}/weeks", headers=headers)
    assert week_res.status_code == 200
    assert len(week_res.json()) >= 1

    tasks_res = client.get(f"/api/roadmap/{rm_id}/tasks", headers=headers)
    assert tasks_res.status_code == 200
    tasks = tasks_res.json()
    assert len(tasks) >= 1
    first_task = tasks[0]
    assert first_task["recommendation_reason"]
    assert first_task["completion_criteria"]

    task_detail = client.get(f"/api/roadmap/tasks/{first_task['id']}", headers=headers)
    assert task_detail.status_code == 200
    assert task_detail.json()["id"] == first_task["id"]


def test_progress_tracking_and_milestones(client):
    headers, _ = _setup_student(client, "progress@example.com")
    roles = client.get("/api/career-roles").json()
    ds = next(r for r in roles if r["title"] == "Data Scientist")
    rm = client.post(
        "/api/roadmap/generate",
        headers=headers,
        json={"career_role_id": ds["id"]},
    ).json()

    tasks = client.get(f"/api/roadmap/{rm['id']}/tasks", headers=headers).json()
    t0 = tasks[0]

    # Start task
    res_start = client.put(
        f"/api/roadmap/tasks/{t0['id']}/progress",
        headers=headers,
        json={"status": "In Progress", "progress_notes": "Started reading docs"},
    )
    assert res_start.status_code == 200
    assert res_start.json()["status"] == "In Progress"

    # Complete task
    res_done = client.put(
        f"/api/roadmap/tasks/{t0['id']}/progress",
        headers=headers,
        json={"status": "Completed", "progress_notes": "Finished exercises"},
    )
    assert res_done.status_code == 200
    assert res_done.json()["status"] == "Completed"

    prog_res = client.get("/api/roadmap/progress", headers=headers)
    assert prog_res.status_code == 200
    assert prog_res.json()["completed_tasks"] >= 1
    assert prog_res.json()["percentage"] > 0

    ms_res = client.get("/api/roadmap/milestones", headers=headers)
    assert ms_res.status_code == 200


def test_preferences_and_adaptive_replan_preserves_completed(client):
    headers, _ = _setup_student(client, "replan@example.com")
    # Update preferences
    pref_res = client.put(
        "/api/roadmap/preferences",
        headers=headers,
        json={
            "hours_per_week": 12,
            "preferred_days": "Mon,Tue,Thu,Sat",
            "session_duration_minutes": 90,
            "preferred_format": "Video & Projects",
            "learning_pace": "Balanced",
        },
    )
    assert pref_res.status_code == 200
    assert pref_res.json()["hours_per_week"] == 12

    roles = client.get("/api/career-roles").json()
    ds = next(r for r in roles if r["title"] == "Data Scientist")
    rm = client.post(
        "/api/roadmap/generate",
        headers=headers,
        json={"career_role_id": ds["id"]},
    ).json()

    tasks = client.get(f"/api/roadmap/{rm['id']}/tasks", headers=headers).json()
    t0 = tasks[0]
    client.put(
        f"/api/roadmap/tasks/{t0['id']}/progress",
        headers=headers,
        json={"status": "Completed", "progress_notes": "Done before replan"},
    )

    replan_res = client.post(
        "/api/roadmap/replan",
        headers=headers,
        json={"reason": "Updated schedule and completed first task"},
    )
    assert replan_res.status_code == 200
    updated_rm = replan_res.json()
    assert updated_rm["current_version"] == 2
    assert updated_rm["progress"]["completed_tasks"] >= 1

    ver_res = client.get(f"/api/roadmap/{rm['id']}/versions", headers=headers)
    assert ver_res.status_code == 200
    assert len(ver_res.json()) >= 2

    hist_res = client.get("/api/roadmap/change-history", headers=headers)
    assert hist_res.status_code == 200
    assert len(hist_res.json()) >= 1


def test_student_data_isolation(client):
    headers1, _ = _setup_student(client, "iso1@example.com")
    headers2, _ = _setup_student(client, "iso2@example.com")
    roles = client.get("/api/career-roles").json()
    ds = next(r for r in roles if r["title"] == "Data Scientist")

    rm1 = client.post(
        "/api/roadmap/generate",
        headers=headers1,
        json={"career_role_id": ds["id"]},
    ).json()

    # Student 2 cannot access Student 1's roadmap
    res = client.get(f"/api/roadmap/{rm1['id']}", headers=headers2)
    assert res.status_code == 404
