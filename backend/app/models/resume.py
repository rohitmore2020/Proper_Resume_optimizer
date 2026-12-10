import enum
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import Boolean, DateTime, Enum, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

JSONType = JSON().with_variant(JSONB(), "postgresql")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class SuggestionStatus(str, enum.Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


class Resume(Base):
    __tablename__ = "resumes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    current_version_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="resumes")
    versions: Mapped[List["ResumeVersion"]] = relationship(
        back_populates="resume",
        cascade="all, delete-orphan",
        order_by="ResumeVersion.version_number.desc()",
    )


class ResumeVersion(Base):
    __tablename__ = "resume_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    resume_id: Mapped[int] = mapped_column(
        ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(512), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(128), nullable=False)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    resume: Mapped["Resume"] = relationship(back_populates="versions")
    parsed_data: Mapped[Optional["ParsedResumeData"]] = relationship(
        back_populates="resume_version", uselist=False, cascade="all, delete-orphan"
    )
    scores: Mapped[List["ResumeScore"]] = relationship(
        back_populates="resume_version", cascade="all, delete-orphan"
    )
    ai_suggestions: Mapped[List["AISuggestion"]] = relationship(
        back_populates="resume_version", cascade="all, delete-orphan"
    )


class ParsedResumeData(Base):
    __tablename__ = "parsed_resume_data"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    resume_version_id: Mapped[int] = mapped_column(
        ForeignKey("resume_versions.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    full_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    education: Mapped[List[Dict[str, Any]]] = mapped_column(JSONType, default=list, nullable=False)
    skills: Mapped[List[str]] = mapped_column(JSONType, default=list, nullable=False)
    technical_skills: Mapped[List[str]] = mapped_column(JSONType, default=list, nullable=False)
    work_experience: Mapped[List[Dict[str, Any]]] = mapped_column(JSONType, default=list, nullable=False)
    internships: Mapped[List[Dict[str, Any]]] = mapped_column(JSONType, default=list, nullable=False)
    projects: Mapped[List[Dict[str, Any]]] = mapped_column(JSONType, default=list, nullable=False)
    certifications: Mapped[List[str]] = mapped_column(JSONType, default=list, nullable=False)
    achievements: Mapped[List[str]] = mapped_column(JSONType, default=list, nullable=False)
    estimated_experience_years: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    embedding: Mapped[Optional[List[float]]] = mapped_column(JSONType, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    resume_version: Mapped["ResumeVersion"] = relationship(back_populates="parsed_data")


class ResumeScore(Base):
    __tablename__ = "resume_scores"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    resume_version_id: Mapped[int] = mapped_column(
        ForeignKey("resume_versions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    job_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("jobs.id", ondelete="SET NULL"), nullable=True, index=True
    )
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)
    keyword_score: Mapped[float] = mapped_column(Float, nullable=False)
    technical_skill_score: Mapped[float] = mapped_column(Float, nullable=False)
    education_score: Mapped[float] = mapped_column(Float, nullable=False)
    experience_score: Mapped[float] = mapped_column(Float, nullable=False)
    structure_score: Mapped[float] = mapped_column(Float, nullable=False)
    completeness_score: Mapped[float] = mapped_column(Float, nullable=False)
    jd_alignment_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    semantic_similarity_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    matching_skills: Mapped[List[str]] = mapped_column(JSONType, default=list, nullable=False)
    missing_skills: Mapped[List[str]] = mapped_column(JSONType, default=list, nullable=False)
    important_keywords: Mapped[List[str]] = mapped_column(JSONType, default=list, nullable=False)
    improvement_areas: Mapped[List[str]] = mapped_column(JSONType, default=list, nullable=False)
    explanation: Mapped[Dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    resume_version: Mapped["ResumeVersion"] = relationship(back_populates="scores")


class AISuggestion(Base):
    __tablename__ = "ai_suggestions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    resume_version_id: Mapped[int] = mapped_column(
        ForeignKey("resume_versions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    job_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("jobs.id", ondelete="SET NULL"), nullable=True, index=True
    )
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    section_name: Mapped[str] = mapped_column(String(128), nullable=False)
    original_text: Mapped[str] = mapped_column(Text, nullable=False)
    suggested_text: Mapped[str] = mapped_column(Text, nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[SuggestionStatus] = mapped_column(
        Enum(SuggestionStatus, values_callable=lambda obj: [e.value for e in obj]),
        default=SuggestionStatus.PENDING,
        nullable=False,
    )
    source: Mapped[str] = mapped_column(String(32), default="openai", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    resume_version: Mapped["ResumeVersion"] = relationship(back_populates="ai_suggestions")

