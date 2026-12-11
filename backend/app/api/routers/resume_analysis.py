import hashlib
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.api.deps import require_role
from app.core.database import get_db
from app.core.redis_client import cache_client
from app.models.job import Job
from app.models.resume import AISuggestion, Resume, ResumeScore, ResumeVersion
from app.models.user import User, UserRole
from app.schemas.resume import (
    AISuggestionResponse,
    ATSScoreResponse,
    GenerateSuggestionsRequest,
    JobMatchRequest,
    ParsedResumeResponse,
    SuggestionActionRequest,
)
from app.services.ai_enhancer import AIEnhancerService
from app.services.ats_scorer import ATSScorerService
from app.services.resume_parser import ParsedResumeResult, ResumeParserService
from app.services.semantic_similarity import SemanticSimilarityService

router = APIRouter(prefix="/resume-analysis", tags=["Resume Analysis"])

parser_service = ResumeParserService()
similarity_service = SemanticSimilarityService()
ats_service = ATSScorerService(parser=parser_service, similarity=similarity_service)
ai_enhancer = AIEnhancerService()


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


def _to_parsed_dataclass(version: ResumeVersion) -> ParsedResumeResult:
    p = version.parsed_data
    if not p:
        return parser_service.parse(version.raw_text)
    return ParsedResumeResult(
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


@router.get("/versions/{version_id}/parsed", response_model=ParsedResumeResponse)
def get_parsed_resume(
    version_id: int,
    current_user: User = Depends(require_role(UserRole.JOB_SEEKER)),
    db: Session = Depends(get_db),
) -> ParsedResumeResponse:
    version = _get_owned_version(db, version_id, current_user.id)
    if not version.parsed_data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parsed data not found.")
    return ParsedResumeResponse.model_validate(version.parsed_data)


@router.post("/match", response_model=ATSScoreResponse)
def match_job_description(
    payload: JobMatchRequest,
    current_user: User = Depends(require_role(UserRole.JOB_SEEKER)),
    db: Session = Depends(get_db),
) -> ATSScoreResponse:
    version = _get_owned_version(db, payload.resume_version_id, current_user.id)

    jd_text = (payload.job_description or "").strip()
    req_skills: List[str] = []
    req_exp = 0
    req_edu = None
    job_embedding = None

    if payload.job_id is not None:
        job = db.query(Job).options(joinedload(Job.skills)).filter(Job.id == payload.job_id).first()
        if not job:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
        jd_text = job.description
        req_skills = [s.skill_name for s in job.skills]
        req_exp = job.experience_required_years
        req_edu = job.education_required
        job_embedding = job.embedding

    if not jd_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide either a job_description or a valid job_id.",
        )

    jd_hash = hashlib.sha256(jd_text.encode("utf-8")).hexdigest()[:16]
    cache_key = f"ats:user:{current_user.id}:match:{version.id}:{payload.job_id or 'custom'}:{jd_hash}"
    cached = cache_client.get_json(cache_key)
    if cached:
        return ATSScoreResponse(**cached)

    parsed_dc = _to_parsed_dataclass(version)
    resume_emb = version.parsed_data.embedding if version.parsed_data else None
    result = ats_service.score_resume(
        raw_text=version.raw_text,
        parsed=parsed_dc,
        job_description=jd_text,
        required_skills=req_skills,
        required_experience_years=req_exp,
        required_education=req_edu,
        resume_embedding=resume_emb,
        job_embedding=job_embedding,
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

    response_obj = ATSScoreResponse.model_validate(score_row)
    cache_client.set_json(cache_key, response_obj.model_dump(mode="json"), ttl_seconds=1800)
    return response_obj


@router.post("/suggestions", response_model=List[AISuggestionResponse])
def generate_ai_suggestions(
    payload: GenerateSuggestionsRequest,
    current_user: User = Depends(require_role(UserRole.JOB_SEEKER)),
    db: Session = Depends(get_db),
) -> List[AISuggestionResponse]:
    version = _get_owned_version(db, payload.resume_version_id, current_user.id)
    jd_text = (payload.job_description or "").strip() or None
    req_skills: List[str] = []

    if payload.job_id is not None:
        job = db.query(Job).options(joinedload(Job.skills)).filter(Job.id == payload.job_id).first()
        if not job:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
        jd_text = job.description
        req_skills = [s.skill_name for s in job.skills]

    parsed_dc = _to_parsed_dataclass(version)
    missing_skills: List[str] = []
    if jd_text:
        ats_res = ats_service.score_resume(
            raw_text=version.raw_text,
            parsed=parsed_dc,
            job_description=jd_text,
            required_skills=req_skills,
        )
        missing_skills = ats_res.missing_skills

    generated = ai_enhancer.generate_suggestions(
        raw_text=version.raw_text,
        parsed=parsed_dc,
        job_description=jd_text,
        missing_skills=missing_skills,
    )

    created_rows: List[AISuggestion] = []
    for item in generated:
        row = AISuggestion(
            resume_version_id=version.id,
            job_id=payload.job_id,
            category=item["category"],
            section_name=item["section_name"],
            original_text=item["original_text"],
            suggested_text=item["suggested_text"],
            rationale=item["rationale"],
            source=item["source"],
        )
        db.add(row)
        created_rows.append(row)

    db.commit()
    for row in created_rows:
        db.refresh(row)

    return [AISuggestionResponse.model_validate(r) for r in created_rows]


@router.get("/versions/{version_id}/suggestions", response_model=List[AISuggestionResponse])
def list_suggestions(
    version_id: int,
    current_user: User = Depends(require_role(UserRole.JOB_SEEKER)),
    db: Session = Depends(get_db),
) -> List[AISuggestionResponse]:
    version = _get_owned_version(db, version_id, current_user.id)
    rows = (
        db.query(AISuggestion)
        .filter(AISuggestion.resume_version_id == version.id)
        .order_by(AISuggestion.created_at.desc())
        .all()
    )
    return [AISuggestionResponse.model_validate(r) for r in rows]


@router.patch("/suggestions/{suggestion_id}", response_model=AISuggestionResponse)
def update_suggestion_status(
    suggestion_id: int,
    payload: SuggestionActionRequest,
    current_user: User = Depends(require_role(UserRole.JOB_SEEKER)),
    db: Session = Depends(get_db),
) -> AISuggestionResponse:
    suggestion = (
        db.query(AISuggestion)
        .join(ResumeVersion, AISuggestion.resume_version_id == ResumeVersion.id)
        .join(Resume, ResumeVersion.resume_id == Resume.id)
        .filter(AISuggestion.id == suggestion_id, Resume.user_id == current_user.id)
        .first()
    )
    if not suggestion:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Suggestion not found.")

    suggestion.status = payload.status
    db.commit()
    db.refresh(suggestion)
    return AISuggestionResponse.model_validate(suggestion)
