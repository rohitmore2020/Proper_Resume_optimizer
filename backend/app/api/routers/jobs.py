from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user, require_role
from app.core.database import get_db
from app.core.redis_client import cache_client
from app.models.job import Job, JobSkill
from app.models.user import User, UserRole
from app.schemas.recruiter import JobCreateRequest, JobResponse, JobSkillSchema, JobUpdateRequest
from app.services.resume_parser import ResumeParserService
from app.services.semantic_similarity import SemanticSimilarityService

router = APIRouter(prefix="/jobs", tags=["Jobs"])

parser_service = ResumeParserService()
similarity_service = SemanticSimilarityService()


def _serialize_job(job: Job) -> JobResponse:
    return JobResponse(
        id=job.id,
        recruiter_id=job.recruiter_id,
        title=job.title,
        company=job.company,
        location=job.location,
        employment_type=job.employment_type,
        description=job.description,
        experience_required_years=job.experience_required_years,
        education_required=job.education_required,
        is_active=job.is_active,
        skills=[JobSkillSchema.model_validate(s) for s in job.skills],
        application_count=len(job.applications) if job.applications is not None else 0,
        created_at=job.created_at,
        updated_at=job.updated_at,
    )


def _get_owned_job(db: Session, job_id: int, recruiter_id: int) -> Job:
    job = (
        db.query(Job)
        .options(joinedload(Job.skills), joinedload(Job.applications))
        .filter(Job.id == job_id, Job.recruiter_id == recruiter_id)
        .first()
    )
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job posting not found.")
    return job


@router.post("", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
def create_job(
    payload: JobCreateRequest,
    current_user: User = Depends(require_role(UserRole.RECRUITER)),
    db: Session = Depends(get_db),
) -> JobResponse:
    embedding = similarity_service.generate_embedding(f"{payload.title}\n{payload.description}")
    job = Job(
        recruiter_id=current_user.id,
        title=payload.title.strip(),
        company=payload.company.strip(),
        location=payload.location.strip(),
        employment_type=payload.employment_type.strip(),
        description=payload.description.strip(),
        experience_required_years=payload.experience_required_years,
        education_required=payload.education_required.strip() if payload.education_required else None,
        is_active=True,
        embedding=embedding,
    )
    db.add(job)
    db.flush()

    skills = list(dict.fromkeys(s.strip() for s in payload.required_skills if s.strip()))
    if not skills:
        extracted_tech, _ = parser_service.extract_skills_from_text(payload.description)
        skills = extracted_tech

    for sk in skills:
        db.add(JobSkill(job_id=job.id, skill_name=sk, is_required=True))

    db.commit()
    loaded = _get_owned_job(db, job.id, current_user.id)
    return _serialize_job(loaded)


@router.get("", response_model=List[JobResponse])
def list_jobs(
    mine: bool = Query(default=False),
    active_only: bool = Query(default=True),
    search: Optional[str] = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[JobResponse]:
    query = db.query(Job).options(joinedload(Job.skills), joinedload(Job.applications))

    if current_user.role == UserRole.RECRUITER and mine:
        query = query.filter(Job.recruiter_id == current_user.id)
    elif active_only:
        query = query.filter(Job.is_active.is_(True))

    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            Job.title.ilike(pattern) | Job.company.ilike(pattern) | Job.description.ilike(pattern)
        )

    jobs = query.order_by(Job.created_at.desc()).offset(skip).limit(limit).all()
    return [_serialize_job(j) for j in jobs]


@router.get("/{job_id}", response_model=JobResponse)
def get_job(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JobResponse:
    job = (
        db.query(Job)
        .options(joinedload(Job.skills), joinedload(Job.applications))
        .filter(Job.id == job_id)
        .first()
    )
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job posting not found.")
    if not job.is_active and job.recruiter_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job posting not found.")
    return _serialize_job(job)


@router.put("/{job_id}", response_model=JobResponse)
def update_job(
    job_id: int,
    payload: JobUpdateRequest,
    current_user: User = Depends(require_role(UserRole.RECRUITER)),
    db: Session = Depends(get_db),
) -> JobResponse:
    job = _get_owned_job(db, job_id, current_user.id)
    update_data = payload.model_dump(exclude_unset=True, exclude={"required_skills"})
    for field, value in update_data.items():
        setattr(job, field, value)

    if payload.description is not None or payload.title is not None:
        job.embedding = similarity_service.generate_embedding(f"{job.title}\n{job.description}")

    if payload.required_skills is not None:
        db.query(JobSkill).filter(JobSkill.job_id == job.id).delete()
        for sk in dict.fromkeys(s.strip() for s in payload.required_skills if s.strip()):
            db.add(JobSkill(job_id=job.id, skill_name=sk, is_required=True))

    db.commit()
    cache_client.delete_pattern(f"ranking:job:{job.id}:*")
    cache_client.delete_pattern(f"ats:user:*:match:*:{job.id}:*")

    loaded = _get_owned_job(db, job.id, current_user.id)
    return _serialize_job(loaded)


@router.patch("/{job_id}/toggle-active", response_model=JobResponse)
def toggle_job_active(
    job_id: int,
    current_user: User = Depends(require_role(UserRole.RECRUITER)),
    db: Session = Depends(get_db),
) -> JobResponse:
    job = _get_owned_job(db, job_id, current_user.id)
    job.is_active = not job.is_active
    db.commit()
    loaded = _get_owned_job(db, job.id, current_user.id)
    return _serialize_job(loaded)


@router.delete("/{job_id}", status_code=status.HTTP_200_OK)
def delete_job(
    job_id: int,
    current_user: User = Depends(require_role(UserRole.RECRUITER)),
    db: Session = Depends(get_db),
) -> dict:
    job = _get_owned_job(db, job_id, current_user.id)
    db.delete(job)
    db.commit()
    cache_client.delete_pattern(f"ranking:job:{job_id}:*")
    return {"message": "Job posting deleted successfully."}
