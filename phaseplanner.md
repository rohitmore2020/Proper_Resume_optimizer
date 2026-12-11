# Phase Planner — AI Resume Optimizer & Candidate Ranking Platform

This document tracks the phase-by-phase design, implementation, testing, and verification of the **AI Resume Optimizer & Candidate Ranking Platform**.

**Working Agreement:**
- Execute strictly **one phase at a time**.
- Brief the user **before starting** each phase.
- At the end of each phase: summarize what was implemented, list files created/modified, run relevant tests, fix any errors, and update the progress checklist below before moving on.

---

## Progress Checklist

- [x] **Phase 1:** Project Inspection and Architecture
- [x] **Phase 2:** Backend Foundation (FastAPI, PostgreSQL, Alembic, Auth & RBAC)
- [x] **Phase 3:** Resume Processing & AI/ML Engine (Parsing, ATS Scoring, Embeddings, AI Suggestions, PDF Export)
- [ ] **Phase 4:** Recruiter Module (Job Management, Applications, Candidate Ranking, Analytics)
- [ ] **Phase 5:** Frontend (Next.js App Router, Landing, Auth, Job Seeker & Recruiter Dashboards)
- [ ] **Phase 6:** End-to-End Integration (Frontend ↔ Backend Workflows & Bug Fixes)
- [ ] **Phase 7:** Infrastructure & Testing (Dockerfiles, Docker Compose, Automated Test Suite)
- [ ] **Phase 8:** Final Polish & Documentation (UI/UX Polish, README, API Docs, ER Diagram, Setup Guide)

---

## Phase Breakdown

### Phase 1: Project Inspection and Architecture
- **Goal:** Inspect the workspace/environment and establish a clean, modular system architecture.
- **Tasks:**
  1. Inspect workspace directory, Git state, and local runtimes (Python, Node.js, npm, Docker, PostgreSQL/Redis).
  2. Define repository structure (`backend/`, `frontend/`, `docs/`, `docker-compose.yml`).
  3. Design normalized PostgreSQL database schema (12 tables, keys, indexes, relationships).
  4. Design modular FastAPI router layout and independent AI/ML service interfaces.
  5. Identify technical risks, dependencies, and fallback strategies.
- **Deliverable:** `docs/ARCHITECTURE.md`
- **Verification:** Architecture covers all functional, security, AI/ML, and infrastructure requirements.

---

### Phase 2: Backend Foundation
- **Goal:** Set up FastAPI, database/ORM, migrations, Redis/rate-limiting, and complete JWT + RBAC authentication.
- **Tasks:**
  1. Create `backend/requirements.txt`, virtual environment, and `.env.example`.
  2. Implement `app/core/` (`config.py`, `database.py`, `security.py`, `redis_client.py`, `rate_limit.py`).
  3. Define all 12 normalized SQLAlchemy 2.0 ORM models and initial Alembic migration.
  4. Implement auth dependencies (`get_current_user`, `require_role`) and routers (`/auth`, `/users`).
  5. Write authentication, refresh-token, profile, and RBAC unit/integration tests.
- **Deliverables:** `backend/app/core/*`, `backend/app/models/*`, `backend/alembic/*`, `backend/app/api/routers/{auth,users}.py`, `backend/tests/test_auth.py`
- **Verification:** `pytest tests/test_auth.py` passes; `/health` and `/docs` respond cleanly.

---

### Phase 3: Resume Processing & AI Engine
- **Goal:** Build independent AI/ML & document services and Job Seeker resume workflows.
- **Tasks:**
  1. Implement `ResumeParserService` (PDF/DOCX extraction, file validation, structured field extraction).
  2. Implement `SemanticSimilarityService` (Sentence Transformers `all-MiniLM-L6-v2` + deterministic fallback, cosine similarity).
  3. Implement `ATSScorerService` (explainable 0–100 scoring across keywords, skills, experience, education, structure, completeness, JD alignment).
  4. Implement `AIEnhancerService` (OpenAI API integration with non-fabrication guardrails + rule-based fallback).
  5. Implement `PDFExporterService` (ATS-friendly PDF export via ReportLab).
  6. Implement Job Seeker routers (`/resumes`, `/resume-analysis`, `/ats`) with Redis caching & cache invalidation.
- **Deliverables:** `backend/app/services/*`, `backend/app/api/routers/{resumes,resume_analysis,ats}.py`, unit & API tests
- **Verification:** Parsing, ATS scoring, semantic similarity, AI suggestions (including fallback), and PDF export tests pass.

---

### Phase 4: Recruiter Module
- **Goal:** Build Recruiter job management, candidate applications, hybrid ranking engine, and analytics.
- **Tasks:**
  1. Implement `CandidateRankingService` (configurable hybrid weights for semantic similarity, skills, experience, education; explainable & assistive).
  2. Implement `/jobs` router (CRUD, required skills, activate/deactivate).
  3. Implement `/applications` router (apply, prevent duplicates, status updates, ownership checks).
  4. Implement `/candidates`, `/ranking`, and `/analytics` routers (filtering, search, ranked lists, aggregate metrics).
  5. Write tests for ranking, duplicate applications, and role-based ownership.
- **Deliverables:** `backend/app/services/candidate_ranker.py`, `backend/app/api/routers/{jobs,applications,candidates,ranking,analytics}.py`, tests
- **Verification:** Recruiter & ranking tests pass; Job Seekers cannot access Recruiter-only endpoints.

---

### Phase 5: Frontend (Next.js SaaS UI)
- **Goal:** Build a modern, commercial-grade SaaS UI with separate Job Seeker and Recruiter dashboards.
- **Tasks:**
  1. Scaffold Next.js (App Router) + TypeScript + Tailwind CSS + shadcn/ui-style components + Recharts + React Hook Form + Zod.
  2. Build Public pages: Landing page, Features, Login, Register.
  3. Build Job Seeker pages: Dashboard, Resume Upload, Resume Analysis, Job Matching, AI Suggestions (side-by-side accept/reject), Resume History, Profile.
  4. Build Recruiter pages: Dashboard, Job Management, Create Job, Applications, Candidate Ranking, Candidate Details, Analytics (Recharts).
  5. Ensure responsive layout, loading skeletons, empty/error states, and toast notifications.
- **Deliverables:** `frontend/src/*`
- **Verification:** `npm run build` / TypeScript type-check passes with zero errors.

---

### Phase 6: Integration
- **Goal:** Connect all frontend flows to live FastAPI endpoints and verify end-to-end user journeys.
- **Tasks:**
  1. Wire JWT auth, token refresh, and role-based route protection.
  2. Test Workflow A (Job Seeker: register → upload → parse → ATS score → JD match → AI suggestions → accept/reject → export PDF → history).
  3. Test Workflow B (Recruiter: register → create job → receive applications → rank candidates → inspect candidate details → view analytics).
  4. Fix any API contract, CORS, or UI state bugs.
- **Verification:** Both end-to-end workflows verified against live backend + frontend.

---

### Phase 7: Infrastructure & Testing
- **Goal:** Containerize the full stack and run comprehensive automated tests.
- **Tasks:**
  1. Create `backend/Dockerfile`, `frontend/Dockerfile`, and `docker-compose.yml` (frontend, backend, PostgreSQL, Redis, volumes, health checks).
  2. Expand automated test suite covering all edge cases (empty resumes, invalid files, missing JDs, duplicate applications, missing API keys, AI failures, unauthorized requests).
  3. Verify `docker compose up --build` configuration and run full `pytest` + `frontend` build checks.
- **Deliverables:** `backend/Dockerfile`, `frontend/Dockerfile`, `docker-compose.yml`, full `backend/tests/*`
- **Verification:** All automated tests pass; Compose configuration validates cleanly.

---

### Phase 8: Final Polish & Documentation
- **Goal:** Polish UI/UX and complete portfolio-ready documentation.
- **Tasks:**
  1. UI/UX polish pass across all dashboards and charts.
  2. Create comprehensive `README.md` with setup instructions, architecture overview, API summary, and database ER diagram (Mermaid).
  3. Final verification of all checklists, environment configs, and clean git status.
- **Deliverables:** `README.md`, updated `phaseplanner.md`, polished codebase
- **Verification:** All 8 phases checked off and verified.
