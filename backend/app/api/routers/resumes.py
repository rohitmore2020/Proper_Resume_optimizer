import uuid
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse, Response
from sqlalchemy.orm import Session, joinedload

from app.api.deps import require_role
from app.core.config import get_settings
from app.core.database import get_db
from app.core.redis_client import cache_client
from app.models.resume import AISuggestion, ParsedResumeData, Resume, ResumeVersion, SuggestionStatus
from app.models.user import User, UserRole
from app.schemas.resume import ResumeResponse
from app.services.pdf_exporter import PDFExporterService
from app.services.resume_parser import ResumeParserService
from app.services.semantic_similarity import SemanticSimilarityService

router = APIRouter(prefix="/resumes", tags=["Resumes"])
settings = get_settings()

ALLOWED_EXTENSIONS = {".pdf", ".docx"}
ALLOWED_MIME_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/octet-stream",
}

parser_service = ResumeParserService()
similarity_service = SemanticSimilarityService()
pdf_exporter = PDFExporterService()


def _get_owned_resume(db: Session, resume_id: int, user_id: int) -> Resume:
    resume = (
        db.query(Resume)
        .options(joinedload(Resume.versions).joinedload(ResumeVersion.parsed_data))
        .filter(Resume.id == resume_id, Resume.user_id == user_id)
        .first()
    )
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    return resume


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


@router.post("/upload", response_model=ResumeResponse, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile = File(...),
    title: Optional[str] = Form(default=None),
    resume_id: Optional[int] = Form(default=None),
    current_user: User = Depends(require_role(UserRole.JOB_SEEKER)),
    db: Session = Depends(get_db),
) -> ResumeResponse:
    if not file.filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Filename is required.")

    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file format. Only PDF and DOCX files are allowed.",
        )

    if file.content_type and file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported MIME type: {file.content_type}",
        )

    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")

    if len(file_bytes) > settings.max_upload_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    try:
        raw_text = parser_service.extract_text(file_bytes, file.filename)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to parse document: {exc}",
        ) from exc

    if not raw_text or len(raw_text.strip()) < 20:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Could not extract meaningful text from the uploaded resume.",
        )

    if resume_id is not None:
        resume = _get_owned_resume(db, resume_id, current_user.id)
        next_version_num = max((v.version_number for v in resume.versions), default=0) + 1
    else:
        resume = Resume(
            user_id=current_user.id,
            title=(title or Path(file.filename).stem)[:255],
        )
        db.add(resume)
        db.flush()
        next_version_num = 1

    safe_name = f"{uuid.uuid4().hex}{ext}"
    dest_path = settings.upload_path / safe_name
    dest_path.write_bytes(file_bytes)

    # Mark older versions inactive
    db.query(ResumeVersion).filter(ResumeVersion.resume_id == resume.id).update({"is_active": False})

    version = ResumeVersion(
        resume_id=resume.id,
        version_number=next_version_num,
        file_name=Path(file.filename).name[:255],
        file_path=str(dest_path),
        file_size=len(file_bytes),
        mime_type=file.content_type or "application/octet-stream",
        raw_text=raw_text,
        is_active=True,
    )
    db.add(version)
    db.flush()

    resume.current_version_id = version.id

    parsed = parser_service.parse(raw_text)
    embedding = similarity_service.generate_embedding(raw_text)

    parsed_record = ParsedResumeData(
        resume_version_id=version.id,
        full_name=parsed.full_name,
        email=parsed.email,
        phone=parsed.phone,
        summary=parsed.summary,
        education=parsed.education,
        skills=parsed.skills,
        technical_skills=parsed.technical_skills,
        work_experience=parsed.work_experience,
        internships=parsed.internships,
        projects=parsed.projects,
        certifications=parsed.certifications,
        achievements=parsed.achievements,
        estimated_experience_years=parsed.estimated_experience_years,
        embedding=embedding,
    )
    db.add(parsed_record)
    db.commit()

    # Invalidate cached scores/matches for this user
    cache_client.delete_pattern(f"ats:user:{current_user.id}:*")

    loaded = _get_owned_resume(db, resume.id, current_user.id)
    return ResumeResponse.model_validate(loaded)


@router.get("", response_model=List[ResumeResponse])
def list_resumes(
    current_user: User = Depends(require_role(UserRole.JOB_SEEKER)),
    db: Session = Depends(get_db),
) -> List[ResumeResponse]:
    resumes = (
        db.query(Resume)
        .options(joinedload(Resume.versions).joinedload(ResumeVersion.parsed_data))
        .filter(Resume.user_id == current_user.id)
        .order_by(Resume.updated_at.desc())
        .all()
    )
    return [ResumeResponse.model_validate(r) for r in resumes]


@router.get("/{resume_id}", response_model=ResumeResponse)
def get_resume(
    resume_id: int,
    current_user: User = Depends(require_role(UserRole.JOB_SEEKER)),
    db: Session = Depends(get_db),
) -> ResumeResponse:
    resume = _get_owned_resume(db, resume_id, current_user.id)
    return ResumeResponse.model_validate(resume)


@router.delete("/{resume_id}", status_code=status.HTTP_200_OK)
def delete_resume(
    resume_id: int,
    current_user: User = Depends(require_role(UserRole.JOB_SEEKER)),
    db: Session = Depends(get_db),
) -> dict:
    resume = _get_owned_resume(db, resume_id, current_user.id)
    for v in resume.versions:
        try:
            Path(v.file_path).unlink(missing_ok=True)
        except OSError:
            pass
    db.delete(resume)
    db.commit()
    cache_client.delete_pattern(f"ats:user:{current_user.id}:*")
    return {"message": "Resume deleted successfully."}


@router.get("/versions/{version_id}/download")
def download_resume_version(
    version_id: int,
    current_user: User = Depends(require_role(UserRole.JOB_SEEKER)),
    db: Session = Depends(get_db),
):
    version = _get_owned_version(db, version_id, current_user.id)
    path = Path(version.file_path)
    if not path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored file not found.")
    return FileResponse(path=path, filename=version.file_name, media_type=version.mime_type)


@router.get("/versions/{version_id}/export-pdf")
def export_improved_pdf(
    version_id: int,
    current_user: User = Depends(require_role(UserRole.JOB_SEEKER)),
    db: Session = Depends(get_db),
):
    version = _get_owned_version(db, version_id, current_user.id)
    accepted = (
        db.query(AISuggestion)
        .filter(
            AISuggestion.resume_version_id == version.id,
            AISuggestion.status == SuggestionStatus.ACCEPTED,
        )
        .all()
    )
    pdf_bytes = pdf_exporter.export_resume_pdf(version, version.parsed_data, accepted)
    export_name = f"{Path(version.file_name).stem}_optimized_v{version.version_number}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{export_name}"'},
    )
