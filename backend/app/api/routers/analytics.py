from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload

from app.api.deps import require_role
from app.core.database import get_db
from app.models.job import Application, ApplicationStatus, Job
from app.models.user import User, UserRole
from app.schemas.recruiter import DistributionBucket, RecruiterAnalyticsResponse

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/recruiter", response_model=RecruiterAnalyticsResponse)
def get_recruiter_analytics(
    current_user: User = Depends(require_role(UserRole.RECRUITER)),
    db: Session = Depends(get_db),
) -> RecruiterAnalyticsResponse:
    jobs = db.query(Job).filter(Job.recruiter_id == current_user.id).all()
    job_ids = [j.id for j in jobs]

    apps = []
    if job_ids:
        apps = (
            db.query(Application)
            .options(joinedload(Application.ranking))
            .filter(Application.job_id.in_(job_ids))
            .all()
        )

    unique_candidates = {a.candidate_id for a in apps}
    scores = [a.ranking.overall_score for a in apps if a.ranking is not None]
    avg_score = round(sum(scores) / len(scores), 1) if scores else 0.0

    status_counts = {s.value: 0 for s in ApplicationStatus}
    for a in apps:
        status_counts[a.status.value] = status_counts.get(a.status.value, 0) + 1

    status_dist = [
        DistributionBucket(label=k.title(), count=v) for k, v in status_counts.items()
    ]

    buckets = {"0-39": 0, "40-59": 0, "60-79": 0, "80-100": 0}
    for s in scores:
        if s < 40:
            buckets["0-39"] += 1
        elif s < 60:
            buckets["40-59"] += 1
        elif s < 80:
            buckets["60-79"] += 1
        else:
            buckets["80-100"] += 1

    ranking_dist = [DistributionBucket(label=k, count=v) for k, v in buckets.items()]

    return RecruiterAnalyticsResponse(
        total_jobs=len(jobs),
        active_jobs=sum(1 for j in jobs if j.is_active),
        total_applications=len(apps),
        total_candidates=len(unique_candidates),
        average_match_score=avg_score,
        application_status_distribution=status_dist,
        ranking_score_distribution=ranking_dist,
    )
