import io

from docx import Document

from app.services.ai_enhancer import AIEnhancerService
from app.services.ats_scorer import ATSScorerService
from app.services.resume_parser import ResumeParserService
from app.services.semantic_similarity import SemanticSimilarityService

SAMPLE_RESUME_TEXT = """
Aarav Sharma
aarav.sharma@example.com | +91 9876543210

Professional Summary
Full-stack software engineer with 2 years of experience building scalable APIs and web apps.

Technical Skills
Python, FastAPI, PostgreSQL, Redis, TypeScript, React, Next.js, Docker, Git

Work Experience
Software Engineer - Acme Tech (2024 - 2026)
- Worked on backend REST APIs using FastAPI and PostgreSQL serving 10000+ users.
- Reduced API latency by 35% through Redis caching and query indexing.

Internships
Backend Intern - CloudLabs (2023)
- Built automated pytest test suites and Docker deployment pipelines.

Projects
AI Resume Optimizer
- Engineered a semantic matching engine using Python and scikit-learn.

Education
B.Tech in Information Technology, Pune University (2024)

Certifications
AWS Certified Cloud Practitioner

Achievements
Winner, Smart India Hackathon 2023
"""


def _make_docx_bytes(text: str) -> bytes:
    doc = Document()
    for line in text.splitlines():
        if line.strip():
            doc.add_paragraph(line.strip())
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_resume_parser_extracts_structured_fields():
    parser = ResumeParserService()
    parsed = parser.parse(SAMPLE_RESUME_TEXT)

    assert parsed.full_name == "Aarav Sharma"
    assert parsed.email == "aarav.sharma@example.com"
    assert "Python" in parsed.technical_skills
    assert "FastAPI" in parsed.technical_skills
    assert "PostgreSQL" in parsed.technical_skills
    assert len(parsed.work_experience) >= 1
    assert len(parsed.internships) >= 1
    assert len(parsed.projects) >= 1
    assert len(parsed.education) >= 1
    assert len(parsed.certifications) >= 1
    assert len(parsed.achievements) >= 1
    assert parsed.estimated_experience_years >= 1.0


def test_semantic_similarity_service():
    sim = SemanticSimilarityService()
    high = sim.compute_text_similarity(
        "Python FastAPI PostgreSQL Docker backend engineer",
        "Looking for a backend engineer skilled in Python, FastAPI, PostgreSQL, and Docker",
    )
    low = sim.compute_text_similarity(
        "Python FastAPI PostgreSQL Docker backend engineer",
        "Pastry chef specializing in French croissants and sourdough baking",
    )
    assert 0.0 <= low <= 1.0
    assert 0.0 <= high <= 1.0
    assert high > low


def test_ats_scorer_with_and_without_jd():
    parser = ResumeParserService()
    scorer = ATSScorerService(parser=parser)
    parsed = parser.parse(SAMPLE_RESUME_TEXT)

    general = scorer.score_resume(SAMPLE_RESUME_TEXT, parsed)
    assert 50.0 <= general.overall_score <= 100.0
    assert "methodology" in general.explanation

    jd = "Seeking a Backend Engineer with Python, FastAPI, PostgreSQL, Redis, Docker, and Kubernetes."
    matched = scorer.score_resume(SAMPLE_RESUME_TEXT, parsed, job_description=jd)
    assert "Python" in matched.matching_skills
    assert "Kubernetes" in matched.missing_skills
    assert matched.semantic_similarity_score > 0.0

    empty_res = scorer.score_resume("", parser.parse(""))
    assert empty_res.overall_score == 0.0


def test_ai_enhancer_fallback_never_fabricates():
    parser = ResumeParserService()
    enhancer = AIEnhancerService()
    parsed = parser.parse(SAMPLE_RESUME_TEXT)
    suggestions = enhancer.generate_suggestions(SAMPLE_RESUME_TEXT, parsed, missing_skills=["Kubernetes"])
    assert len(suggestions) >= 2
    assert all(s["source"] == "rule_fallback" for s in suggestions)


def test_resume_upload_analysis_suggestions_and_pdf_export_api(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "seeker_ai@example.com",
            "password": "StrongPassword123!",
            "full_name": "Aarav Sharma",
            "role": "job_seeker",
        },
    )
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Reject invalid file extension
    bad_upload = client.post(
        "/api/v1/resumes/upload",
        files={"file": ("resume.txt", b"Plain text resume", "text/plain")},
        headers=headers,
    )
    assert bad_upload.status_code == 400

    # Upload valid DOCX
    docx_bytes = _make_docx_bytes(SAMPLE_RESUME_TEXT)
    up = client.post(
        "/api/v1/resumes/upload",
        files={
            "file": (
                "aarav_resume.docx",
                docx_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
        data={"title": "Backend Engineer Resume"},
        headers=headers,
    )
    assert up.status_code == 201, up.text
    resume_data = up.json()
    resume_id = resume_data["id"]
    version_id = resume_data["current_version_id"]

    # Parsed data
    parsed_res = client.get(f"/api/v1/resume-analysis/versions/{version_id}/parsed", headers=headers)
    assert parsed_res.status_code == 200
    assert "Python" in parsed_res.json()["technical_skills"]

    # ATS score
    ats_res = client.post(
        "/api/v1/ats/score",
        json={"resume_version_id": version_id},
        headers=headers,
    )
    assert ats_res.status_code == 200
    assert ats_res.json()["overall_score"] > 0

    # JD match
    match_res = client.post(
        "/api/v1/resume-analysis/match",
        json={
            "resume_version_id": version_id,
            "job_description": "Backend Engineer with Python, FastAPI, PostgreSQL, Redis, Kubernetes.",
        },
        headers=headers,
    )
    assert match_res.status_code == 200
    assert "Kubernetes" in match_res.json()["missing_skills"]

    # AI suggestions + accept first suggestion
    sug_res = client.post(
        "/api/v1/resume-analysis/suggestions",
        json={"resume_version_id": version_id},
        headers=headers,
    )
    assert sug_res.status_code == 200
    suggestions = sug_res.json()
    assert len(suggestions) >= 1
    first_id = suggestions[0]["id"]

    acc_res = client.patch(
        f"/api/v1/resume-analysis/suggestions/{first_id}",
        json={"status": "accepted"},
        headers=headers,
    )
    assert acc_res.status_code == 200
    assert acc_res.json()["status"] == "accepted"

    # Export improved PDF
    pdf_res = client.get(f"/api/v1/resumes/versions/{version_id}/export-pdf", headers=headers)
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF")

    # History
    hist_res = client.get(f"/api/v1/ats/history/{resume_id}", headers=headers)
    assert hist_res.status_code == 200
    assert len(hist_res.json()) >= 2
