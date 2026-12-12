from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.api.deps import require_role
from app.core.database import get_db
from app.core.redis_client import cache_client
from app.models.job import Application, CandidateRanking, Job
from app.models.resume import Resume, ResumeVersion
from app.models.user import User, UserRole
from app.schemas.recruiter import (
    ApplicationCreateRequest,
    ApplicationResponse,
    ApplicationStatusUpdateRequest,
)
from app.services.candidate_ranker import CandidateRankingService

router = APIRouter(prefix="/applications", tags=["Applications"])
ranking_service = CandidateRankingService()


def _serialize_application(app_obj: Application) -> ApplicationResponse:
    cand_name = (
        app_obj.candidate.profile.full_name
        if app_obj.candidate and app_obj.candidate.profile
        else (app_obj.candidate.email if app_obj.candidate else None)
    )
    return ApplicationResponse(
        id=app_obj.id,
        job_id=app_obj.job_id,
        candidate_id=app_obj.candidate_id,
        resume_version_id=app_obj.resume_version_id,
        status=app_obj.status,
        cover_note=app_obj.cover_note,
        job_title=app_obj.job.title if app_obj.job else None,
        company=app_obj.job.company if app_obj.job else None,
        candidate_name=cand_name,
        candidate_email=app_obj.candidate.email if app_obj.candidate else None,
        overall_score=app_obj.ranking.overall_score if app_obj.ranking else None,
        created_at=app_obj.created_at,
        updated_at=app_obj.updated_at,
    )


@router.post("", response_model=ApplicationResponse, status_code=status.HTTP_201_CREATED)
def apply_to_job(
    payload: ApplicationCreateRequest,
    current_user: User = Depends(require_role(UserRole.JOB_SEEKER)),
    db: Session = Depends(get_db),
) -> ApplicationResponse:
    job = db.query(Job).options(joinedload(Job.skills)).filter(Job.id == payload.job_id).first()
    if not job or not job.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job posting not found or is no longer accepting applications.",
        )

    version = (
        db.query(ResumeVersion)
        .join(Resume, ResumeVersion.resume_id == Resume.id)
        .options(joinedload(ResumeVersion.parsed_data))
        .filter(ResumeVersion.id == payload.resume_version_id, Resume.user_id == current_user.id)
        .first()
    )
    if not version:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume version not found or not owned by you.",
        )

    existing = (
        db.query(Application)
        .filter(Application.job_id == job.id, Application.candidate_id == current_user.id)
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You have already applied to this job.",
        )

    application = Application(
        job_id=job.id,
        candidate_id=current_user.id,
        resume_version_id=version.id,
        cover_note=payload.cover_note.strip() if payload.cover_note else None,
    )
    db.add(application)
    db.flush()

    breakdown = ranking_service.score_candidate(job, version, version.parsed_data)
    ranking = CandidateRanking(
        job_id=job.id,
        application_id=application.id,
        overall_score=breakdown.overall_score,
        semantic_similarity_score=breakdown.semantic_similarity_score,
        skill_match_score=breakdown.skill_match_score,
        experience_score=breakdown.experience_score,
        education_score=breakdown.education_score,
        matching_skills=breakdown.matching_skills,
        missing_skills=breakdown.missing_skills,
        explanation=breakdown.explanation,
    )
    db.add(ranking)
    db.commit()

    cache_client.delete_pattern(f"ranking:job:{job.id}:*")

    loaded = (
        db.query(Application)
        .options(
            joinedload(Application.job),
            joinedload(Application.candidate).joinedload(User.profile),
            joinedload(Application.ranking),
        )
        .filter(Application.id == application.id)
        .first()
    )
    return _serialize_application(loaded)


@router.get("/me", response_model=List[ApplicationResponse])
def list_my_applications(
    current_user: User = Depends(require_role(UserRole.JOB_SEEKER)),
    db: Session = Depends(get_db),
) -> List[ApplicationResponse]:
    apps = (
        db.query(Application)
        .options(
            joinedload(Application.job),
            joinedload(Application.candidate).joinedload(User.profile),
            joinedload(Application.ranking),
        )
        .filter(Application.candidate_id == current_user.id)
        .order_by(Application.created_at.desc())
        .all()
    )
    return [_serialize_application(a) for a in apps]


@router.get("/job/{job_id}", response_model=List[ApplicationResponse])
def list_job_applications(
    job_id: int,
    current_user: User = Depends(require_role(UserRole.RECRUITER)),
    db: Session = Depends(get_db),
) -> List[ApplicationResponse]:
    job = db.query(Job).filter(Job.id == job_id, Job.recruiter_id == current_user.id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job posting not found.")

    apps = (
        db.query(Application)
        .options(
            joinedload(Application.job),
            joinedload(Application.candidate).joinedload(User.profile),
            joinedload(Application.ranking),
        )
        .filter(Application.job_id == job.id)
        .order_by(Application.created_at.desc())
        .all()
    )
    return [_serialize_application(a) for a in apps]


@router.patch("/{application_id}/status", response_model=ApplicationResponse)
def update_application_status(
    application_id: int,
    payload: ApplicationStatusUpdateRequest,
    current_user: User = Depends(require_role(UserRole.RECRUITER)),
    db: Session = Depends(get_db),
) -> ApplicationResponse:
    application = (
        db.query(Application)
        .join(Job, Application.job_id == Job.id)
        .options(
            joinedload(Application.job),
            joinedload(Application.candidate).joinedload(User.profile),
            joinedload(Application.ranking),
        )
        .filter(Application.id == application_id, Job.recruiter_id == current_user.id)
        .first()
    )
    if not application:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found.")

    application.status = payload.status
    db.commit()
    db.refresh(application)
    cache_client.delete_pattern(f"ranking:job:{application.job_id}:*")
    return _serialize_application(application)
