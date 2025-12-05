import random
import time
from celery import Celery, Task
from sqlalchemy.orm import Session
from .config import settings
from .database import SessionLocal
from .models import Job, JobStatus, Metric
from .rate_limiter import decrement_concurrent_jobs, increment_concurrent_jobs
from .logger import log_event

celery_app = Celery(
    "worker",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)


class DBTask(Task):
    abstract = True

    def __call__(self, *args, **kwargs):
        self.db: Session = SessionLocal()
        try:
            return self.run(*args, **kwargs)
        finally:
            self.db.close()


@celery_app.task(bind=True, base=DBTask, max_retries=settings.job_max_retries)
def process_job(self, job_db_id: int, user_id: str):
    job = self.db.query(Job).filter(Job.id == job_db_id).one_or_none()
    if not job:
        log_event("error", "Job not found in worker", job_id=str(job_db_id))
        return

    job.attempts += 1
    job.status = JobStatus.RUNNING
    self.db.commit()
    increment_concurrent_jobs(user_id)
    log_event("info", "Job started", job_id=job.job_id)

    try:
        # Simulate processing delay
        delay = random.randint(10,15)
        time.sleep(delay)

        # Random failure to test retries / DLQ
        if random.random() < 0.5:
            log_event("error", "Job Failed", job_id=job.job_id)
            raise ValueError("Random failure during processing")

        job.status = JobStatus.DONE
        job.error_message = None
        self.db.commit()

        _update_metrics(self.db, success=True, retries=job.attempts - 1)
        log_event("info", "Job finished", job_id=job.job_id)
        decrement_concurrent_jobs(user_id)
    except Exception as exc:
        if job.attempts < job.max_retries:
            _update_metrics(self.db, success=False, retries=1)
            log_event("error", "Job failed, scheduling retry", job_id=job.job_id)
            raise self.retry(countdown=settings.job_retry_delay_seconds, exc=exc)
        else:
            job.status = JobStatus.DLQ
            job.in_dlq = True
            job.error_message = str(exc)
            self.db.commit()
            _update_metrics(self.db, success=False, retries=1, final_fail=True)
            log_event("error", "Job moved to DLQ", job_id=job.job_id)
            decrement_concurrent_jobs(user_id)
        


def _update_metrics(db: Session, success: bool, retries: int = 0, final_fail: bool = False):
    m = db.query(Metric).first()
    if not m:
        m = Metric(total_jobs=0, total_failed=0, total_retries=0)
        db.add(m)
        db.flush() 
    m.total_jobs += 1 if success or final_fail else 0
    m.total_retries += retries
    if final_fail:
        m.total_failed += 1
    db.commit()
