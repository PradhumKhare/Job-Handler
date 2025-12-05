from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from uuid import uuid4
from typing import List, Optional

from ..database import get_db
from ..models import Job, JobStatus, Metric
from ..schemas import JobCreate, JobResponse, JobStatusResponse, MetricsResponse
from ..auth import get_current_user
from ..rate_limiter import check_rate_limits
from ..tasks import process_job
from ..logger import log_event

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("/", response_model=JobResponse)
def submit_job(
    job_in: JobCreate,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user),
):
    # Idempotency check
    if job_in.idempotency_key:
        existing = (
            db.query(Job)
            .filter(
                Job.user_id == user_id,
                Job.idempotency_key == job_in.idempotency_key,
            )
            .order_by(Job.created_at.desc())
            .first()
        )
        if existing:
            log_event(
                "info",
                "Idempotent job submission returns existing job",
                job_id=existing.job_id,
            )
            return existing

    check_rate_limits(user_id)

    # Create DB job entry
    job = Job(
        user_id=user_id,
        payload=job_in.payload,
        status=JobStatus.PENDING,
        max_retries=3,
        idempotency_key=job_in.idempotency_key,
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    task = process_job.apply_async(args=[job.id, user_id])
    job.job_id = task.id
    db.commit()
    db.refresh(job)

    log_event("info", "Job submitted", job_id=job.job_id)
    return job


@router.get("/{job_id}", response_model=JobStatusResponse)
def get_job_status(
    job_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user),
):
    job = (
        db.query(Job)
        .filter(Job.job_id == job_id, Job.user_id == user_id)
        .one_or_none()
    )
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    return JobStatusResponse(
        status=job.status,
        attempts=job.attempts,
        in_dlq=job.in_dlq,
        error_message=job.error_message,
    )


@router.get("/", response_model=List[JobResponse])
def list_jobs(
    status_filter: Optional[JobStatus] = None,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user),
):
    q = db.query(Job).filter(Job.user_id == user_id)
    if status_filter:
        q = q.filter(Job.status == status_filter)
    jobs = q.order_by(Job.created_at.desc()).limit(100).all()
    return jobs


@router.get("/dlq/items", response_model=List[JobResponse])
def list_dlq_jobs(
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user),
):
    jobs = (
        db.query(Job)
        .filter(Job.user_id == user_id, Job.in_dlq == True)  # noqa: E712
        .order_by(Job.created_at.desc())
        .all()
    )
    return jobs


@router.get("/metrics/basic", response_model=MetricsResponse)
def get_metrics(db: Session = Depends(get_db)):
    m = db.query(Metric).first()
    if not m:
        return MetricsResponse(total_jobs=0, total_failed=0, total_retries=0)
    return MetricsResponse(
        total_jobs=m.total_jobs,
        total_failed=m.total_failed,
        total_retries=m.total_retries,
    )
