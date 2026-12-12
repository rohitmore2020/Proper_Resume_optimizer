import io
from unittest.mock import patch

from docx import Document

from app.services.ai_enhancer import AIEnhancerService
from app.services.resume_parser import ResumeParserService


def _register_token(client, email: str, role: str) -> str:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "full_name": "Edge Case User",
            "role": role,
        },
    )
    assert res.status_code == 201
    return res.json()["access_token"]


def _valid_docx_bytes() -> bytes:
    doc = Document()
    doc.add_paragraph("Edge Case Candidate")
    doc.add_paragraph("edge@example.com")
    doc.add_paragraph("Skills: Python, FastAPI, PostgreSQL")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_empty_and_invalid_resume_uploads(client):
    token = _register_token(client, "edge_seeker@example.com", "job_seeker")
    headers = {"Authorization": f"Bearer {token}"}

    # Empty file bytes
    empty_res = client.post(
        "/api/v1/resumes/upload",
        files={"file": ("empty.pdf", b"", "application/pdf")},
        headers=headers,
    )
    assert empty_res.status_code == 400

    # Invalid file extension
    invalid_ext = client.post(
        "/api/v1/resumes/upload",
        files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
        headers=headers,
    )
    assert invalid_ext.status_code == 400

    # Empty DOCX (no meaningful text)
    doc = Document()
    buf = io.BytesIO()
    doc.save(buf)
    empty_docx = client.post(
        "/api/v1/resumes/upload",
        files={
            "file": (
                "blank.docx",
                buf.getvalue(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
        headers=headers,
    )
    assert empty_docx.status_code == 400


def test_missing_job_description_in_match(client):
    token = _register_token(client, "match_edge@example.com", "job_seeker")
    headers = {"Authorization": f"Bearer {token}"}

    up = client.post(
        "/api/v1/resumes/upload",
        files={
            "file": (
                "valid.docx",
                _valid_docx_bytes(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
        headers=headers,
    )
    assert up.status_code == 201
    ver_id = up.json()["current_version_id"]

    res = client.post(
        "/api/v1/resume-analysis/match",
        json={"resume_version_id": ver_id, "job_description": "   "},
        headers=headers,
    )
    assert res.status_code == 400


def test_openai_failure_graceful_fallback(monkeypatch):
    parser = ResumeParserService()
    enhancer = AIEnhancerService()
    raw = "Aarav Sharma\nSkills: Python, FastAPI\nProjects\nAPI Service\n- Worked on backend APIs."
    parsed = parser.parse(raw)

    # Simulate OPENAI_API_KEY present but OpenAI API raising an exception
    from app.services import ai_enhancer as mod

    monkeypatch.setattr(mod.settings, "OPENAI_API_KEY", "sk-fake-test-key")
    with patch.object(enhancer, "_generate_with_openai", side_effect=RuntimeError("API timeout")):
        suggestions = enhancer.generate_suggestions(raw, parsed)

    assert len(suggestions) >= 1
    assert all(s["source"] == "rule_fallback" for s in suggestions)


def test_unauthorized_and_cross_role_endpoints(client):
    seeker_token = _register_token(client, "unauth_seeker@example.com", "job_seeker")
    recruiter_token = _register_token(client, "unauth_recruiter@example.com", "recruiter")

    # Unauthenticated
    assert client.get("/api/v1/resumes").status_code == 401
    assert client.get("/api/v1/analytics/recruiter").status_code == 401

    # Recruiter cannot access seeker-only upload
    assert (
        client.get(
            "/api/v1/resumes",
            headers={"Authorization": f"Bearer {recruiter_token}"},
        ).status_code
        == 403
    )

    # Seeker cannot access recruiter-only analytics
    assert (
        client.get(
            "/api/v1/analytics/recruiter",
            headers={"Authorization": f"Bearer {seeker_token}"},
        ).status_code
        == 403
    )
