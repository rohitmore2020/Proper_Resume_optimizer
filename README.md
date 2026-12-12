# AI Resume Optimizer & Candidate Ranking Platform

A production-quality, full-stack SaaS platform built for **Job Seekers** and **Recruiters** featuring structured PDF/DOCX resume parsing, explainable ATS scoring, semantic job-resume matching, non-fabricating AI resume suggestions, optimized PDF export, and assistive hybrid candidate ranking.

---

## Core Features

### For Job Seekers
- **Resume Upload & Versioning:** Upload PDF and DOCX resumes (validated by type & size), maintain multiple versions, download originals, and compare versions.
- **Structured NLP Parsing:** Extracts full name, email, phone, summary, education, skills, technical skills, work experience, internships, projects, certifications, and achievements into PostgreSQL.
- **Explainable ATS Scoring (0–100):** Evaluates keyword relevance, technical skill overlap, experience, education, structure, completeness, and JD alignment with transparent weights and methodology disclosure.
- **Semantic Job Matching:** Uses semantic embeddings + cosine similarity to compare resumes against posted jobs or pasted job descriptions, highlighting matching skills, missing skills, and improvement areas.
- **AI Resume Enhancement:** Integrates the OpenAI API (`gpt-4o-mini`) with strict non-fabrication guardrails and deterministic rule-based fallback. Displays original vs. suggested edits side by side with Accept/Reject controls.
- **ATS-Friendly PDF Export:** Exports an improved, single-column PDF incorporating accepted suggestions.

### For Recruiters
- **Job Management:** Create, edit, pause/activate, and delete job postings with required skills, experience, and education criteria.
- **Explainable Candidate Ranking Engine:** Hybrid weighted ranking combining semantic similarity, skill overlap, experience, and education (configurable weights). Assistive-only—never auto-rejects candidates.
- **Candidate Directory & Inspection:** Filter applicants by skills, minimum experience, and search query; view parsed profiles and download resumes.
- **Analytics Dashboard:** Interactive Recharts visualizations for application status distribution and candidate match score buckets.

---

## Technology Stack

- **Frontend:** Next.js 15 (App Router), TypeScript, Tailwind CSS, Recharts, React Hook Form, Zod, Lucide Icons
- **Backend:** Python, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic
- **Database & Cache:** PostgreSQL 16, Redis 7 (with graceful in-memory fallback in dev/test)
- **AI/ML:** OpenAI API, Sentence Transformers (`all-MiniLM-L6-v2` with `HashingVectorizer` fallback), scikit-learn, NumPy, `pypdf`, `python-docx`, ReportLab
- **Infrastructure:** Docker, Docker Compose

---

## Architecture & Database ER Diagram

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the complete system architecture and [phaseplanner.md](phaseplanner.md) for the 8-phase build log.

```mermaid
erDiagram
    USERS ||--|| USER_PROFILES : has
    USERS ||--o{ REFRESH_TOKENS : owns
    USERS ||--o{ RESUMES : uploads
    USERS ||--o{ JOBS : posts
    USERS ||--o{ APPLICATIONS : submits
    RESUMES ||--o{ RESUME_VERSIONS : contains
    RESUME_VERSIONS ||--|| PARSED_RESUME_DATA : parsed_into
    RESUME_VERSIONS ||--o{ RESUME_SCORES : evaluated_by
    RESUME_VERSIONS ||--o{ AI_SUGGESTIONS : receives
    JOBS ||--o{ JOB_SKILLS : requires
    JOBS ||--o{ APPLICATIONS : receives
    APPLICATIONS ||--|| CANDIDATE_RANKINGS : ranked_by
```

---

## API Endpoints (`/api/v1`)

| Router | Key Endpoints |
| --- | --- |
| `/auth` | `POST /register`, `POST /login`, `POST /refresh`, `POST /logout`, `GET /me` |
| `/users` | `GET /profile`, `PUT /profile` |
| `/resumes` | `POST /upload`, `GET /`, `GET /{id}`, `DELETE /{id}`, `GET /versions/{id}/download`, `GET /versions/{id}/export-pdf` |
| `/resume-analysis` | `GET /versions/{id}/parsed`, `POST /match`, `POST /suggestions`, `GET /versions/{id}/suggestions`, `PATCH /suggestions/{id}` |
| `/ats` | `POST /score`, `GET /history/{resume_id}`, `GET /compare` |
| `/jobs` | `POST /`, `GET /`, `GET /{id}`, `PUT /{id}`, `PATCH /{id}/toggle-active`, `DELETE /{id}` |
| `/applications` | `POST /`, `GET /me`, `GET /job/{job_id}`, `PATCH /{id}/status` |
| `/candidates` | `GET /`, `GET /{application_id}`, `GET /{application_id}/resume` |
| `/ranking` | `POST /jobs/{job_id}/rank`, `GET /jobs/{job_id}` |
| `/analytics` | `GET /recruiter` |

Interactive Swagger documentation is available at `http://localhost:8000/docs`.

---

## Quick Start (Docker Compose)

1. Copy the example environment file and optionally set `OPENAI_API_KEY` and `SECRET_KEY`:
   ```bash
   cp .env.example .env
   ```
2. Build and start all services (PostgreSQL, Redis, FastAPI Backend, Next.js Frontend):
   ```bash
   docker compose up --build
   ```
3. Access the platform:
   - **Frontend:** http://localhost:3000
   - **Backend API & Swagger Docs:** http://localhost:8000/docs

---

## Local Development & Testing

### Backend
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Run automated tests:
```bash
cd backend
.venv/bin/pytest -v
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

Build check:
```bash
cd frontend
npm run build
```
