from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    JSON,
    Enum,
    Boolean,
    func,
    ForeignKey,
)
from sqlalchemy.orm import relationship
import enum
from .database import Base


class JobStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"
    DLQ = "dlq"


class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(String, unique=True, index=True)  # Celery task id
    user_id = Column(String, index=True)  # tenant id from JWT
    payload = Column(JSON, nullable=False)
    status = Column(Enum(JobStatus), default=JobStatus.PENDING, index=True)
    attempts = Column(Integer, default=0)
    max_retries = Column(Integer, default=3)
    error_message = Column(String, nullable=True)
    idempotency_key = Column(String, index=True, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    in_dlq = Column(Boolean, default=False)


class Metric(Base):
    __tablename__ = "metrics"

    id = Column(Integer, primary_key=True, index=True)
    total_jobs = Column(Integer, default=0)
    total_failed = Column(Integer, default=0)
    total_retries = Column(Integer, default=0)
