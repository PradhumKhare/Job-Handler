import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_env: str = "dev"
    app_host: str = "0.0.0.0"
    app_port: int = 8000

    jwt_secret: str
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60

    postgres_user: str
    postgres_password: str
    postgres_db: str
    postgres_host: str = "postgres"
    postgres_port: int = 5432

    redis_url: str
    celery_broker_url: str
    celery_result_backend: str

    max_concurrent_jobs_per_user: int = 3
    max_new_jobs_per_minute: int = 10
    job_max_retries: int = 3
    job_retry_delay_seconds: int = 5

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
