from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from sqlalchemy.orm import Session
from typing import Dict
from ..database import get_db
from ..auth import get_current_user
from ..models import Job

router = APIRouter(prefix="/ws", tags=["websocket"])


@router.websocket("/jobs/{job_id}")
async def job_status_ws(
    websocket: WebSocket,
    job_id: str,
    db: Session = Depends(get_db),
):
    await websocket.accept()
    # For demo, no JWT in WS; in production use query param / cookie auth.
    try:
        while True:
            job = db.query(Job).filter(Job.job_id == job_id).one_or_none()
            if job:
                await websocket.send_json(
                    {
                        "job_id": job.job_id,
                        "status": job.status,
                        "attempts": job.attempts,
                        "in_dlq": job.in_dlq,
                        "error_message": job.error_message,
                    }
                )
                if(job.status in ("done", "failed", "dlq")):
                    break
            await websocket.receive_text()  # simple keepalive or client ping

    except WebSocketDisconnect:
        return
