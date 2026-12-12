from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.job import ApplicationStatus
from app.schemas.resume import ParsedResumeResponse


class JobSkillSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: Optional[int] = None
    skill_name: str = Field(..., min_length=1, max_length=128)
    is_required: bool = True


class JobCreateRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=255)
    company: str = Field(..., min_length=2, max_length=255)
    location: str = Field(default="Remote", max_length=255)
    employment_type: str = Field(default="Full-time", max_length=64)
    description: str = Field(..., min_length=20)
    experience_required_years: int = Field(default=0, ge=0, le=50)
    education_required: Optional[str] = Field(default=None, max_length=255)
    required_skills: List[str] = Field(default_factory=list)


class JobUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=255)
    company: Optional[str] = Field(default=None, min_length=2, max_length=255)
    location: Optional[str] = Field(default=None, max_length=255)
    employment_type: Optional[str] = Field(default=None, max_length=64)
    description: Optional[str] = Field(default=None, min_length=20)
    experience_required_years: Optional[int] = Field(default=None, ge=0, le=50)
    education_required: Optional[str] = Field(default=None, max_length=255)
    is_active: Optional[bool] = None
    required_skills: Optional[List[str]] = None


class JobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    recruiter_id: int
    title: str
    company: str
    location: str
    employment_type: str
    description: str
    experience_required_years: int
    education_required: Optional[str] = None
    is_active: bool
    skills: List[JobSkillSchema] = []
    application_count: int = 0
    created_at: datetime
    updated_at: datetime


class ApplicationCreateRequest(BaseModel):
    job_id: int
    resume_version_id: int
    cover_note: Optional[str] = Field(default=None, max_length=2000)


class ApplicationStatusUpdateRequest(BaseModel):
    status: ApplicationStatus


class ApplicationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_id: int
    candidate_id: int
    resume_version_id: int
    status: ApplicationStatus
    cover_note: Optional[str] = None
    job_title: Optional[str] = None
    company: Optional[str] = None
    candidate_name: Optional[str] = None
    candidate_email: Optional[str] = None
    overall_score: Optional[float] = None
    created_at: datetime
    updated_at: datetime


class CandidateSummaryResponse(BaseModel):
    application_id: int
    candidate_id: int
    job_id: int
    job_title: str
    full_name: str
    email: str
    status: ApplicationStatus
    experience_years: float
    skills: List[str] = []
    education: List[Dict[str, Any]] = []
    overall_score: Optional[float] = None
    applied_at: datetime


class CandidateDetailResponse(BaseModel):
    application_id: int
    candidate_id: int
    job_id: int
    job_title: str
    status: ApplicationStatus
    cover_note: Optional[str] = None
    resume_version_id: int
    resume_file_name: str
    parsed_data: Optional[ParsedResumeResponse] = None
    ranking: Optional["CandidateRankingResponse"] = None
    applied_at: datetime


class CandidateRankingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_id: int
    application_id: int
    candidate_id: int
    candidate_name: str
    candidate_email: str
    status: ApplicationStatus
    rank_position: int
    overall_score: float
    semantic_similarity_score: float
    skill_match_score: float
    experience_score: float
    education_score: float
    matching_skills: List[str] = []
    missing_skills: List[str] = []
    relevant_experience_years: float = 0.0
    education: List[Dict[str, Any]] = []
    resume_download_url: str
    explanation: Dict[str, Any] = {}


class DistributionBucket(BaseModel):
    label: str
    count: int


class RecruiterAnalyticsResponse(BaseModel):
    total_jobs: int
    active_jobs: int
    total_applications: int
    total_candidates: int
    average_match_score: float
    application_status_distribution: List[DistributionBucket]
    ranking_score_distribution: List[DistributionBucket]
