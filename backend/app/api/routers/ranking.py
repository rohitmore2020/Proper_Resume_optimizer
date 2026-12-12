from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.api.deps import require_role
from app.core.database import get_db
from app.core.redis_client import cache_client
from app.models.job import Application, CandidateRanking, Job
from app.models.resume import ResumeVersion
from app.models.user import User, UserRole
from app.schemas.recruiter import CandidateRankingResponse
from app.services.candidate_ranker import CandidateRankingService

router = APIRouter(prefix="/ranking", tags=["Candidate Ranking"])
ranking_service = CandidateRankingService()


def _build_ranking_response(app_obj: Application, rank_obj: CandidateRanking) -> CandidateRankingResponse:
    parsed = app_obj.resume_version.parsed_data if app_obj.resume_version else None
    cand_name = (
        app_obj.candidate.profile.full_name
        if app_obj.candidate and app_obj.candidate.profile
        else (parsed.full_name if parsed and parsed.full_name else app_obj.candidate.email)
    )
    return CandidateRankingResponse(
        id=rank_obj.id,
        job_id=rank_obj.job_id,
        application_id=app_obj.id,
        candidate_id=app_obj.candidate_id,
        candidate_name=cand_name,
        candidate_email=app_obj.candidate.email,
        status=app_obj.status,
        rank_position=rank_obj.rank_position,
        overall_score=rank_obj.overall_score,
        semantic_similarity_score=rank_obj.semantic_similarity_score,
        skill_match_score=rank_obj.skill_match_score,
        experience_score=rank_obj.experience_score,
        education_score=rank_obj.education_score,
        matching_skills=rank_obj.matching_skills,
        missing_skills=rank_obj.missing_skills,
        relevant_experience_years=parsed.estimated_experience_years if parsed else 0.0,
        education=parsed.education if parsed else [],
        resume_download_url=f"/api/v1/candidates/{app_obj.id}/resume",
        explanation=rank_obj.explanation,
    )


@router.post("/jobs/{job_id}/rank", response_model=List[CandidateRankingResponse])
def rank_job_candidates(
    job_id: int,
    current_user: User = Depends(require_role(UserRole.RECRUITER)),
    db: Session = Depends(get_db),
) -> List[CandidateRankingResponse]:
    job = (
        db.query(Job)
        .options(joinedload(Job.skills))
        .filter(Job.id == job_id, Job.recruiter_id == current_user.id)
        .first()
    )
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job posting not found.")

    apps = (
        db.query(Application)
        .options(
            joinedload(Application.candidate).joinedload(User.profile),
            joinedload(Application.resume_version).joinedload(ResumeVersion.parsed_data),
            joinedload(Application.ranking),
        )
        .filter(Application.job_id == job.id)
        .all()
    )

    scored_pairs = []
    for app_obj in apps:
        parsed = app_obj.resume_version.parsed_data
        breakdown = ranking_service.score_candidate(job, app_obj.resume_version, parsed)
        rank_row = app_obj.ranking
        if rank_row is None:
            rank_row = CandidateRanking(job_id=job.id, application_id=app_obj.id, overall_score=0.0,
                                        semantic_similarity_score=0.0, skill_match_score=0.0,
                                        experience_score=0.0, education_score=0.0)
            db.add(rank_row)

        rank_row.overall_score = breakdown.overall_score
        rank_row.semantic_similarity_score = breakdown.semantic_similarity_score
        rank_row.skill_match_score = breakdown.skill_match_score
        rank_row.experience_score = breakdown.experience_score
        rank_row.education_score = breakdown.education_score
        rank_row.matching_skills = breakdown.matching_skills
        rank_row.missing_skills = breakdown.missing_skills
        rank_row.explanation = breakdown.explanation
        scored_pairs.append((app_obj, rank_row))

    scored_pairs.sort(key=lambda pair: pair[1].overall_score, reverse=True)
    for idx, (_, rank_row) in enumerate(scored_pairs, start=1):
        rank_row.rank_position = idx

    db.commit()
    for _, rank_row in scored_pairs:
        db.refresh(rank_row)

    results = [_build_ranking_response(app_obj, rank_row) for app_obj, rank_row in scored_pairs]
    cache_client.set_json(
        f"ranking:job:{job.id}:list",
        [r.model_dump(mode="json") for r in results],
        ttl_seconds=1800,
    )
    return results


@router.get("/jobs/{job_id}", response_model=List[CandidateRankingResponse])
def get_job_rankings(
    job_id: int,
    current_user: User = Depends(require_role(UserRole.RECRUITER)),
    db: Session = Depends(get_db),
) -> List[CandidateRankingResponse]:
    job = db.query(Job).filter(Job.id == job_id, Job.recruiter_id == current_user.id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job posting not found.")

    cached = cache_client.get_json(f"ranking:job:{job.id}:list")
    if cached:
        return [CandidateRankingResponse(**item) for item in cached]

    return rank_job_candidates(job_id=job.id, current_user=current_user, db=db)
