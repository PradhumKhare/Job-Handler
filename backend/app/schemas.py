from pydantic import BaseModel
from typing import Any, Optional
from datetime import datetime
from .models import JobStatus


class JobCreate(BaseModel):
    payload: Any
    idempotency_key: Optional[str] = None


class JobResponse(BaseModel):
    id: int
    job_id: str
    user_id: str
    status: JobStatus
    attempts: int
    in_dlq: bool
    error_message: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True


class JobStatusResponse(BaseModel):
    status: JobStatus
    attempts: int
    in_dlq: bool
    error_message: Optional[str]


class MetricsResponse(BaseModel):
    total_jobs: int
    total_failed: int
    total_retries: int
