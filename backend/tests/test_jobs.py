from fastapi.testclient import TestClient
from app.main import app
from app.auth import create_access_token

client = TestClient(app)


def auth_headers(user_id="test-user"):
    token = create_access_token(user_id)
    return {"Authorization": f"Bearer {token}"}


def test_submit_and_get_job_status(monkeypatch):
    # For unit test, monkeypatch Celery to run synchronously
    from app import tasks

    def sync_apply_async(*args, **kwargs):
        class R:
            id = "test-task-id"
        # directly call task
        job_db_id, user_id = args[0]
        tasks.process_job(job_db_id, user_id)  # this will run synchronously
        return R()

    monkeypatch.setattr(tasks.process_job, "apply_async", sync_apply_async)

    # submit
    payload = {"payload": {"foo": "bar"}, "idempotency_key": "key-1"}
    r = client.post("/jobs/", json=payload, headers=auth_headers())
    assert r.status_code == 200
    job = r.json()
    job_id = job["job_id"]
    assert job["status"] in ("running", "done", "failed", "dlq")

    # status
    r2 = client.get(f"/jobs/{job_id}", headers=auth_headers())
    assert r2.status_code == 200
    data = r2.json()
    assert "status" in data
    assert "attempts" in data
