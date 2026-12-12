from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session, joinedload

from app.api.deps import require_role
from app.core.database import get_db
from app.models.job import Application, Job
from app.models.resume import ResumeVersion
from app.models.user import User, UserRole
from app.schemas.recruiter import (
    CandidateDetailResponse,
    CandidateRankingResponse,
    CandidateSummaryResponse,
)
from app.schemas.resume import ParsedResumeResponse

router = APIRouter(prefix="/candidates", tags=["Candidates"])


def _get_recruiter_application(db: Session, application_id: int, recruiter_id: int) -> Application:
    app_obj = (
        db.query(Application)
        .join(Job, Application.job_id == Job.id)
        .options(
            joinedload(Application.job),
            joinedload(Application.candidate).joinedload(User.profile),
            joinedload(Application.resume_version).joinedload(ResumeVersion.parsed_data),
            joinedload(Application.ranking),
        )
        .filter(Application.id == application_id, Job.recruiter_id == recruiter_id)
        .first()
    )
    if not app_obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate application not found.")
    return app_obj


@router.get("", response_model=List[CandidateSummaryResponse])
def list_candidates(
    job_id: Optional[int] = Query(default=None),
    skill: Optional[str] = Query(default=None),
    min_experience: Optional[float] = Query(default=None, ge=0),
    search: Optional[str] = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    current_user: User = Depends(require_role(UserRole.RECRUITER)),
    db: Session = Depends(get_db),
) -> List[CandidateSummaryResponse]:
    query = (
        db.query(Application)
        .join(Job, Application.job_id == Job.id)
        .options(
            joinedload(Application.job),
            joinedload(Application.candidate).joinedload(User.profile),
            joinedload(Application.resume_version).joinedload(ResumeVersion.parsed_data),
            joinedload(Application.ranking),
        )
        .filter(Job.recruiter_id == current_user.id)
    )

    if job_id is not None:
        query = query.filter(Application.job_id == job_id)

    apps = query.order_by(Application.created_at.desc()).all()

    results: List[CandidateSummaryResponse] = []
    skill_lower = skill.strip().lower() if skill else None
    search_lower = search.strip().lower() if search else None

    for a in apps:
        parsed = a.resume_version.parsed_data if a.resume_version else None
        full_name = (
            a.candidate.profile.full_name
            if a.candidate and a.candidate.profile
            else (parsed.full_name if parsed and parsed.full_name else a.candidate.email)
        )
        email = a.candidate.email
        exp_years = parsed.estimated_experience_years if parsed else 0.0
        skills = parsed.technical_skills if parsed else []
        education = parsed.education if parsed else []

        if min_experience is not None and exp_years < min_experience:
            continue
        if skill_lower and not any(skill_lower in s.lower() for s in (skills + (parsed.skills if parsed else []))):
            continue
        if search_lower and not (
            search_lower in full_name.lower()
            or search_lower in email.lower()
            or search_lower in a.job.title.lower()
        ):
            continue

        results.append(
            CandidateSummaryResponse(
                application_id=a.id,
                candidate_id=a.candidate_id,
                job_id=a.job_id,
                job_title=a.job.title,
                full_name=full_name,
                email=email,
                status=a.status,
                experience_years=exp_years,
                skills=skills,
                education=education,
                overall_score=a.ranking.overall_score if a.ranking else None,
                applied_at=a.created_at,
            )
        )

    return results[skip : skip + limit]


@router.get("/{application_id}", response_model=CandidateDetailResponse)
def get_candidate_detail(
    application_id: int,
    current_user: User = Depends(require_role(UserRole.RECRUITER)),
    db: Session = Depends(get_db),
) -> CandidateDetailResponse:
    a = _get_recruiter_application(db, application_id, current_user.id)
    parsed = a.resume_version.parsed_data if a.resume_version else None
    ranking_resp = None
    if a.ranking:
        cand_name = (
            a.candidate.profile.full_name
            if a.candidate and a.candidate.profile
            else a.candidate.email
        )
        ranking_resp = CandidateRankingResponse(
            id=a.ranking.id,
            job_id=a.job_id,
            application_id=a.id,
            candidate_id=a.candidate_id,
            candidate_name=cand_name,
            candidate_email=a.candidate.email,
            status=a.status,
            rank_position=a.ranking.rank_position,
            overall_score=a.ranking.overall_score,
            semantic_similarity_score=a.ranking.semantic_similarity_score,
            skill_match_score=a.ranking.skill_match_score,
            experience_score=a.ranking.experience_score,
            education_score=a.ranking.education_score,
            matching_skills=a.ranking.matching_skills,
            missing_skills=a.ranking.missing_skills,
            relevant_experience_years=parsed.estimated_experience_years if parsed else 0.0,
            education=parsed.education if parsed else [],
            resume_download_url=f"/api/v1/candidates/{a.id}/resume",
            explanation=a.ranking.explanation,
        )

    return CandidateDetailResponse(
        application_id=a.id,
        candidate_id=a.candidate_id,
        job_id=a.job_id,
        job_title=a.job.title,
        status=a.status,
        cover_note=a.cover_note,
        resume_version_id=a.resume_version_id,
        resume_file_name=a.resume_version.file_name,
        parsed_data=ParsedResumeResponse.model_validate(parsed) if parsed else None,
        ranking=ranking_resp,
        applied_at=a.created_at,
    )


@router.get("/{application_id}/resume")
def download_candidate_resume(
    application_id: int,
    current_user: User = Depends(require_role(UserRole.RECRUITER)),
    db: Session = Depends(get_db),
):
    a = _get_recruiter_application(db, application_id, current_user.id)
    path = Path(a.resume_version.file_path)
    if not path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume file not found.")
    return FileResponse(
        path=path,
        filename=a.resume_version.file_name,
        media_type=a.resume_version.mime_type,
    )
