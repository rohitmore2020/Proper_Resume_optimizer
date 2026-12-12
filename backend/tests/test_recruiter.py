import io
from docx import Document


def _make_docx_bytes(text: str) -> bytes:
    doc = Document()
    for line in text.splitlines():
        if line.strip():
            doc.add_paragraph(line.strip())
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _register_and_token(client, email: str, role: str, full_name: str) -> str:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "full_name": full_name,
            "role": role,
        },
    )
    assert res.status_code == 201, res.text
    return res.json()["access_token"]


def _upload_resume(client, token: str, text: str, filename: str) -> int:
    docx_bytes = _make_docx_bytes(text)
    res = client.post(
        "/api/v1/resumes/upload",
        files={
            "file": (
                filename,
                docx_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 201, res.text
    return res.json()["current_version_id"]


def test_recruiter_job_application_ranking_and_analytics(client):
    recruiter_token = _register_and_token(client, "recruiter@acme.com", "recruiter", "Riya Kapoor")
    other_recruiter_token = _register_and_token(client, "other@acme.com", "recruiter", "Other Recruiter")
    seeker1_token = _register_and_token(client, "strong@dev.com", "job_seeker", "Aarav Strong")
    seeker2_token = _register_and_token(client, "junior@dev.com", "job_seeker", "Neha Junior")

    rec_headers = {"Authorization": f"Bearer {recruiter_token}"}
    s1_headers = {"Authorization": f"Bearer {seeker1_token}"}
    s2_headers = {"Authorization": f"Bearer {seeker2_token}"}

    # Job seeker cannot create a job
    denied_job = client.post(
        "/api/v1/jobs",
        json={
            "title": "Backend Engineer",
            "company": "Acme",
            "description": "Python FastAPI PostgreSQL Redis Docker backend role.",
        },
        headers=s1_headers,
    )
    assert denied_job.status_code == 403

    # Recruiter creates job
    job_res = client.post(
        "/api/v1/jobs",
        json={
            "title": "Senior Backend Engineer",
            "company": "Acme Cloud",
            "location": "Bengaluru",
            "employment_type": "Full-time",
            "description": "We need a backend engineer experienced in Python, FastAPI, PostgreSQL, Redis, and Docker.",
            "experience_required_years": 2,
            "education_required": "B.Tech",
            "required_skills": ["Python", "FastAPI", "PostgreSQL", "Redis", "Docker"],
        },
        headers=rec_headers,
    )
    assert job_res.status_code == 201, job_res.text
    job_id = job_res.json()["id"]

    # Upload resumes
    strong_text = """
    Aarav Strong
    strong@dev.com
    Experience
    Backend Engineer (2023 - 2026) - 3 years experience
    - Built microservices with Python, FastAPI, PostgreSQL, Redis, and Docker.
    Education
    B.Tech in Computer Science (2023)
    """
    weak_text = """
    Neha Junior
    junior@dev.com
    Projects
    Portfolio Website using HTML and CSS.
    Education
    Diploma in Design (2024)
    """
    v1_id = _upload_resume(client, seeker1_token, strong_text, "aarav.docx")
    v2_id = _upload_resume(client, seeker2_token, weak_text, "neha.docx")

    # Apply to job
    app1 = client.post(
        "/api/v1/applications",
        json={"job_id": job_id, "resume_version_id": v1_id, "cover_note": "Excited to apply!"},
        headers=s1_headers,
    )
    assert app1.status_code == 201, app1.text
    app1_id = app1.json()["id"]

    # Duplicate application prevented
    dup_app = client.post(
        "/api/v1/applications",
        json={"job_id": job_id, "resume_version_id": v1_id},
        headers=s1_headers,
    )
    assert dup_app.status_code == 409

    app2 = client.post(
        "/api/v1/applications",
        json={"job_id": job_id, "resume_version_id": v2_id},
        headers=s2_headers,
    )
    assert app2.status_code == 201

    # Rank candidates
    rank_res = client.post(f"/api/v1/ranking/jobs/{job_id}/rank", headers=rec_headers)
    assert rank_res.status_code == 200, rank_res.text
    ranked = rank_res.json()
    assert len(ranked) == 2
    assert ranked[0]["candidate_email"] == "strong@dev.com"
    assert ranked[0]["rank_position"] == 1
    assert ranked[0]["overall_score"] > ranked[1]["overall_score"]
    assert "Python" in ranked[0]["matching_skills"]
    assert "assistive" in ranked[0]["explanation"]["note"].lower()

    # Other recruiter cannot view rankings or candidates for this job
    other_headers = {"Authorization": f"Bearer {other_recruiter_token}"}
    assert client.get(f"/api/v1/ranking/jobs/{job_id}", headers=other_headers).status_code == 404
    assert client.get(f"/api/v1/candidates/{app1_id}", headers=other_headers).status_code == 404

    # Filter candidates by skill
    filtered = client.get("/api/v1/candidates?skill=FastAPI", headers=rec_headers)
    assert filtered.status_code == 200
    assert len(filtered.json()) == 1
    assert filtered.json()[0]["email"] == "strong@dev.com"

    # Candidate detail & resume download
    detail = client.get(f"/api/v1/candidates/{app1_id}", headers=rec_headers)
    assert detail.status_code == 200
    assert detail.json()["parsed_data"]["email"] == "strong@dev.com"

    dl = client.get(f"/api/v1/candidates/{app1_id}/resume", headers=rec_headers)
    assert dl.status_code == 200

    # Manual status update
    status_upd = client.patch(
        f"/api/v1/applications/{app1_id}/status",
        json={"status": "shortlisted"},
        headers=rec_headers,
    )
    assert status_upd.status_code == 200
    assert status_upd.json()["status"] == "shortlisted"

    # Analytics
    analytics = client.get("/api/v1/analytics/recruiter", headers=rec_headers)
    assert analytics.status_code == 200
    a_data = analytics.json()
    assert a_data["total_jobs"] == 1
    assert a_data["active_jobs"] == 1
    assert a_data["total_applications"] == 2
    assert a_data["total_candidates"] == 2
    assert a_data["average_match_score"] > 0

    # Toggle active
    tog = client.patch(f"/api/v1/jobs/{job_id}/toggle-active", headers=rec_headers)
    assert tog.status_code == 200
    assert tog.json()["is_active"] is False
