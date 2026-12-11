from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.resume import SuggestionStatus


class ParsedResumeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    resume_version_id: int
    full_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    summary: Optional[str] = None
    education: List[Dict[str, Any]] = []
    skills: List[str] = []
    technical_skills: List[str] = []
    work_experience: List[Dict[str, Any]] = []
    internships: List[Dict[str, Any]] = []
    projects: List[Dict[str, Any]] = []
    certifications: List[str] = []
    achievements: List[str] = []
    estimated_experience_years: float = 0.0
    created_at: datetime


class ResumeVersionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    resume_id: int
    version_number: int
    file_name: str
    file_size: int
    mime_type: str
    is_active: bool
    created_at: datetime
    parsed_data: Optional[ParsedResumeResponse] = None


class ResumeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    title: str
    current_version_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    versions: List[ResumeVersionResponse] = []


class ATSScoreRequest(BaseModel):
    resume_version_id: int
    job_id: Optional[int] = None
    job_description: Optional[str] = None
    required_skills: Optional[List[str]] = None
    required_experience_years: int = Field(default=0, ge=0, le=50)
    required_education: Optional[str] = None


class ATSScoreResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    resume_version_id: int
    job_id: Optional[int] = None
    overall_score: float
    keyword_score: float
    technical_skill_score: float
    education_score: float
    experience_score: float
    structure_score: float
    completeness_score: float
    jd_alignment_score: float
    semantic_similarity_score: float
    matching_skills: List[str] = []
    missing_skills: List[str] = []
    important_keywords: List[str] = []
    improvement_areas: List[str] = []
    explanation: Dict[str, Any] = {}
    created_at: datetime


class JobMatchRequest(BaseModel):
    resume_version_id: int
    job_id: Optional[int] = None
    job_description: Optional[str] = None


class GenerateSuggestionsRequest(BaseModel):
    resume_version_id: int
    job_id: Optional[int] = None
    job_description: Optional[str] = None


class SuggestionActionRequest(BaseModel):
    status: SuggestionStatus


class AISuggestionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    resume_version_id: int
    job_id: Optional[int] = None
    category: str
    section_name: str
    original_text: str
    suggested_text: str
    rationale: str
    status: SuggestionStatus
    source: str
    created_at: datetime


class VersionComparisonResponse(BaseModel):
    version_a_id: int
    version_b_id: int
    version_a_number: int
    version_b_number: int
    score_a: Optional[float] = None
    score_b: Optional[float] = None
    score_delta: Optional[float] = None
    added_skills: List[str] = []
    removed_skills: List[str] = []
    common_skills: List[str] = []
