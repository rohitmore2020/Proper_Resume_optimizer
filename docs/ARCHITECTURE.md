# Architecture & Implementation Plan: AI Resume Optimizer & Candidate Ranking Platform

## 1. System Overview

The **AI Resume Optimizer & Candidate Ranking Platform** is a production-grade, multi-role SaaS application serving **Job Seekers** and **Recruiters**.

```
+-------------------------------------------------------------------+
|                        Next.js App Router                         |
|  TypeScript | Tailwind CSS | shadcn/ui | Recharts | RHF + Zod     |
+---------------------------------+---------------------------------+
                                  | REST / JSON + JWT Bearer
                                  v
+-------------------------------------------------------------------+
|                        FastAPI Backend                            |
|  /auth  /users  /resumes  /resume-analysis  /ats                  |
|  /jobs  /applications  /candidates  /ranking  /analytics          |
+--------+------------------------+------------------------+--------+
         |                        |                        |
         v                        v                        v
+-----------------+     +------------------+     +------------------+
|   PostgreSQL    |     |      Redis       |     |   AI / ML Layer  |
| SQLAlchemy 2.0  |     | Caching & Rate   |     | SentenceTransf.  |
| Alembic         |     | Limiting         |     | OpenAI + NLP     |
+-----------------+     +------------------+     +------------------+
```

## 2. Repository Structure

```
Proper_Resume_optimizer/
├── backend/
│   ├── alembic/                  # Alembic migrations
│   ├── app/
│   │   ├── api/
│   │   │   ├── deps.py           # Auth, RBAC, DB, Redis dependencies
│   │   │   └── routers/          # Modular FastAPI routers
│   │   ├── core/                 # Config, DB, Security, Redis, Rate limiting
│   │   ├── models/               # Normalized SQLAlchemy 2.0 ORM models
│   │   ├── schemas/              # Pydantic v2 request/response schemas
│   │   ├── services/             # Independent business & AI/ML services
│   │   └── main.py
│   ├── tests/                    # Pytest unit & integration tests
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── app/                  # Next.js App Router pages
│   │   ├── components/           # UI & feature components
│   │   ├── lib/                  # API client, auth context, Zod schemas
│   │   └── types/                # TypeScript interfaces
│   ├── Dockerfile
│   └── package.json
├── docs/
│   └── ARCHITECTURE.md
├── docker-compose.yml
├── .env.example
├── phaseplanner.md
└── README.md
```

## 3. Normalized Database Schema (PostgreSQL + Alembic)

1. `users` — `id`, `email` (unique), `hashed_password`, `role` (`job_seeker` | `recruiter`), `is_active`, timestamps.
2. `user_profiles` — `id`, `user_id` (FK, unique), `full_name`, `phone`, `location`, `headline`, `bio`, `linkedin_url`, `github_url`, `company_name`, `years_of_experience`, timestamps.
3. `refresh_tokens` — `id`, `user_id` (FK), `token_hash` (unique), `expires_at`, `revoked`, `created_at`.
4. `resumes` — `id`, `user_id` (FK), `title`, `current_version_id`, timestamps.
5. `resume_versions` — `id`, `resume_id` (FK), `version_number`, `file_name`, `file_path`, `file_size`, `mime_type`, `raw_text`, `is_active`, `created_at`.
6. `parsed_resume_data` — `id`, `resume_version_id` (FK, unique), `full_name`, `email`, `phone`, `summary`, `education` (JSON), `skills` (JSON), `technical_skills` (JSON), `work_experience` (JSON), `internships` (JSON), `projects` (JSON), `certifications` (JSON), `achievements` (JSON), `estimated_experience_years`, `embedding` (JSON), timestamps.
7. `jobs` — `id`, `recruiter_id` (FK), `title`, `company`, `location`, `employment_type`, `description`, `experience_required_years`, `education_required`, `is_active`, `embedding` (JSON), timestamps.
8. `job_skills` — `id`, `job_id` (FK), `skill_name`, `is_required`.
9. `applications` — `id`, `job_id` (FK), `candidate_id` (FK), `resume_version_id` (FK), `status`, `cover_note`, timestamps. Unique constraint on `(job_id, candidate_id)`.
10. `resume_scores` — `id`, `resume_version_id` (FK), `job_id` (FK nullable), `overall_score`, `keyword_score`, `technical_skill_score`, `education_score`, `experience_score`, `structure_score`, `completeness_score`, `jd_alignment_score`, `semantic_similarity_score`, `matching_skills`, `missing_skills`, `important_keywords`, `improvement_areas`, `explanation`, `created_at`.
11. `candidate_rankings` — `id`, `job_id` (FK), `application_id` (FK, unique), `overall_score`, `semantic_similarity_score`, `skill_match_score`, `experience_score`, `education_score`, `matching_skills`, `missing_skills`, `explanation`, `rank_position`, timestamps.
12. `ai_suggestions` — `id`, `resume_version_id` (FK), `job_id` (FK nullable), `category`, `section_name`, `original_text`, `suggested_text`, `rationale`, `status` (`pending` | `accepted` | `rejected`), `source` (`openai` | `rule_fallback`), timestamps.

## 4. Modular Backend API Routers (`/api/v1`)

- `/auth`: register, login, refresh, logout, me
- `/users`: profile get/update
- `/resumes`: upload PDF/DOCX, list, get versions, replace/add version, delete, download original, export improved PDF
- `/resume-analysis`: parsed data view, job description matching, AI suggestion generation, accept/reject suggestion
- `/ats`: ATS score evaluation, score history, version comparison
- `/jobs`: create, list (public active + recruiter's own), update, activate/deactivate, delete
- `/applications`: apply to job, list candidate's applications, list job's applications (recruiter), update status
- `/candidates`: search/filter candidates for recruiter's jobs, view parsed candidate details
- `/ranking`: compute/fetch ranked candidates for a job with explainable breakdown
- `/analytics`: recruiter dashboard KPIs and distribution charts

## 5. AI/ML Services & Guardrails

1. **Resume Parsing Service**: `pypdf` & `python-docx` text extraction + NLP/regex section segmentation and curated skill taxonomy extraction.
2. **ATS Scoring Service**: Transparent 0–100 scoring across keyword relevance, technical skills, experience, education, structure, completeness, and JD alignment. Explicitly states it is an internal explainable heuristic/NLP engine, not an external ATS vendor score.
3. **Semantic Similarity Service**: `sentence-transformers/all-MiniLM-L6-v2` embeddings + cosine similarity, with a deterministic L2-normalized `HashingVectorizer` fallback if model weights cannot be downloaded offline.
4. **Candidate Ranking Service**: Hybrid weighted score (`W_SEMANTIC=0.35`, `W_SKILLS=0.35`, `W_EXPERIENCE=0.20`, `W_EDUCATION=0.10`, configurable via env). Assistive only—never auto-rejects candidates.
5. **AI Resume Enhancement Service**: OpenAI API (`gpt-4o-mini`) with strict non-fabrication prompt guardrails + rule-based fallback if `OPENAI_API_KEY` is missing or fails.
6. **Caching**: Redis caches ATS/JD matching and ranking results, invalidating keys whenever a resume version or job description is updated.

## 6. Identified Risks & Mitigations

| Risk | Mitigation |
| --- | --- |
| Docker daemon stopped during local dev | Provide `docker-compose.yml` for full container stack while supporting local SQLite/in-memory Redis fallback for pytest. |
| Offline / missing HuggingFace model download | Lazy-load SentenceTransformer with automatic deterministic `HashingVectorizer` fallback. |
| Missing or failing `OPENAI_API_KEY` | Graceful fallback to deterministic rule-based enhancement suggestions with explicit `source` metadata. |
| Python 3.14 wheel availability | Pin compatible modern versions in `backend/requirements.txt` and verify in `backend/.venv`. |
