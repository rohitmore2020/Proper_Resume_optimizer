from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.api.deps import require_role
from app.core.database import get_db
from app.core.redis_client import cache_client
from app.models.job import Job
from app.models.resume import Resume, ResumeScore, ResumeVersion
from app.models.user import User, UserRole
from app.schemas.resume import ATSScoreRequest, ATSScoreResponse, VersionComparisonResponse
from app.services.ats_scorer import ATSScorerService
from app.services.resume_parser import ParsedResumeResult, ResumeParserService
from app.services.semantic_similarity import SemanticSimilarityService

router = APIRouter(prefix="/ats", tags=["ATS Scoring"])

parser_service = ResumeParserService()
similarity_service = SemanticSimilarityService()
ats_service = ATSScorerService(parser=parser_service, similarity=similarity_service)


def _get_owned_version(db: Session, version_id: int, user_id: int) -> ResumeVersion:
    version = (
        db.query(ResumeVersion)
        .join(Resume, ResumeVersion.resume_id == Resume.id)
        .options(joinedload(ResumeVersion.parsed_data))
        .filter(ResumeVersion.id == version_id, Resume.user_id == user_id)
        .first()
    )
    if not version:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume version not found.")
    return version


@router.post("/score", response_model=ATSScoreResponse)
def evaluate_ats_score(
    payload: ATSScoreRequest,
    current_user: User = Depends(require_role(UserRole.JOB_SEEKER)),
    db: Session = Depends(get_db),
) -> ATSScoreResponse:
    version = _get_owned_version(db, payload.resume_version_id, current_user.id)

    jd_text = payload.job_description
    req_skills = payload.required_skills
    req_exp = payload.required_experience_years
    req_edu = payload.required_education
    job_emb = None

    if payload.job_id is not None:
        job = db.query(Job).options(joinedload(Job.skills)).filter(Job.id == payload.job_id).first()
        if not job:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
        jd_text = job.description
        req_skills = [s.skill_name for s in job.skills]
        req_exp = job.experience_required_years
        req_edu = job.education_required
        job_emb = job.embedding

    cache_key = f"ats:user:{current_user.id}:score:{version.id}:{payload.job_id or 'general'}"
    if not jd_text:
        cached = cache_client.get_json(cache_key)
        if cached:
            return ATSScoreResponse(**cached)

    p = version.parsed_data
    parsed_dc = (
        ParsedResumeResult(
            full_name=p.full_name,
            email=p.email,
            phone=p.phone,
            summary=p.summary,
            education=p.education,
            skills=p.skills,
            technical_skills=p.technical_skills,
            work_experience=p.work_experience,
            internships=p.internships,
            projects=p.projects,
            certifications=p.certifications,
            achievements=p.achievements,
            estimated_experience_years=p.estimated_experience_years,
        )
        if p
        else parser_service.parse(version.raw_text)
    )

    result = ats_service.score_resume(
        raw_text=version.raw_text,
        parsed=parsed_dc,
        job_description=jd_text,
        required_skills=req_skills,
        required_experience_years=req_exp,
        required_education=req_edu,
        resume_embedding=p.embedding if p else None,
        job_embedding=job_emb,
    )

    score_row = ResumeScore(
        resume_version_id=version.id,
        job_id=payload.job_id,
        overall_score=result.overall_score,
        keyword_score=result.keyword_score,
        technical_skill_score=result.technical_skill_score,
        education_score=result.education_score,
        experience_score=result.experience_score,
        structure_score=result.structure_score,
        completeness_score=result.completeness_score,
        jd_alignment_score=result.jd_alignment_score,
        semantic_similarity_score=result.semantic_similarity_score,
        matching_skills=result.matching_skills,
        missing_skills=result.missing_skills,
        important_keywords=result.important_keywords,
        improvement_areas=result.improvement_areas,
        explanation=result.explanation,
    )
    db.add(score_row)
    db.commit()
    db.refresh(score_row)

    resp = ATSScoreResponse.model_validate(score_row)
    if not jd_text:
        cache_client.set_json(cache_key, resp.model_dump(mode="json"), ttl_seconds=1800)
    return resp


@router.get("/history/{resume_id}", response_model=List[ATSScoreResponse])
def get_score_history(
    resume_id: int,
    current_user: User = Depends(require_role(UserRole.JOB_SEEKER)),
    db: Session = Depends(get_db),
) -> List[ATSScoreResponse]:
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == current_user.id).first()
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")

    scores = (
        db.query(ResumeScore)
        .join(ResumeVersion, ResumeScore.resume_version_id == ResumeVersion.id)
        .filter(ResumeVersion.resume_id == resume.id)
        .order_by(ResumeScore.created_at.desc())
        .all()
    )
    return [ATSScoreResponse.model_validate(s) for s in scores]


@router.get("/compare", response_model=VersionComparisonResponse)
def compare_versions(
    version_a_id: int = Query(...),
    version_b_id: int = Query(...),
    current_user: User = Depends(require_role(UserRole.JOB_SEEKER)),
    db: Session = Depends(get_db),
) -> VersionComparisonResponse:
    va = _get_owned_version(db, version_a_id, current_user.id)
    vb = _get_owned_version(db, version_b_id, current_user.id)

    score_a_row = (
        db.query(ResumeScore)
        .filter(ResumeScore.resume_version_id == va.id)
        .order_by(ResumeScore.created_at.desc())
        .first()
    )
    score_b_row = (
        db.query(ResumeScore)
        .filter(ResumeScore.resume_version_id == vb.id)
        .order_by(ResumeScore.created_at.desc())
        .first()
    )

    skills_a = set(va.parsed_data.technical_skills if va.parsed_data else [])
    skills_b = set(vb.parsed_data.technical_skills if vb.parsed_data else [])

    score_a = score_a_row.overall_score if score_a_row else None
    score_b = score_b_row.overall_score if score_b_row else None
    delta = round(score_b - score_a, 1) if (score_a is not None and score_b is not None) else None

    return VersionComparisonResponse(
        version_a_id=va.id,
        version_b_id=vb.id,
        version_a_number=va.version_number,
        version_b_number=vb.version_number,
        score_a=score_a,
        score_b=score_b,
        score_delta=delta,
        added_skills=sorted(skills_b - skills_a),
        removed_skills=sorted(skills_a - skills_b),
        common_skills=sorted(skills_a & skills_b),
    )
