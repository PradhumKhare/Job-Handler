import time
from fastapi import HTTPException, status
import redis
from .config import settings
from .logger import log_event

redis_client = redis.Redis.from_url(settings.redis_url, decode_responses=True)

CONCURRENCY_KEY = "user:{user_id}:concurrent"
RATE_KEY = "user:{user_id}:rate"


def check_rate_limits(user_id: str):
    # Simple rate limiting: max N new jobs/min
    rate_key = RATE_KEY.format(user_id=user_id)
    current = redis_client.get(rate_key)
    if current and int(current) >= settings.max_new_jobs_per_minute:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded (new jobs per minute)",
        )
    pipe = redis_client.pipeline()
    pipe.incr(rate_key, 1)
    pipe.expire(rate_key, 60)
    pipe.execute()

    # Concurrency limit: max M concurrent jobs
    concurrent_key = CONCURRENCY_KEY.format(user_id=user_id)
    c = redis_client.get(concurrent_key)
    log_event("info", "Concurrency for " + user_id + " is " + str(c))
    if c and int(c) >= settings.max_concurrent_jobs_per_user:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Concurrency limit exceeded (running jobs)",
        )


def increment_concurrent_jobs(user_id: str):
    log_event("info", "Incrementing concurrent jobs " + user_id)
    concurrent_key = CONCURRENCY_KEY.format(user_id=user_id)
    redis_client.incr(concurrent_key, 1)


def decrement_concurrent_jobs(user_id: str):
    log_event("info", "Decrement concurrent jobs " + user_id)
    concurrent_key = CONCURRENCY_KEY.format(user_id=user_id)
    pipe = redis_client.pipeline()
    pipe.decr(concurrent_key, 1)
    pipe.expire(concurrent_key, 100000)
    pipe.execute()
