from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from .database import Base, engine, get_db
from .routes import jobs, websocket
from .auth import create_access_token
from .models import Metric

from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os


Base.metadata.create_all(bind=engine)

app = FastAPI(title="Distributed Job Queue Prototype")

STATIC_DIR = os.path.join(os.path.dirname(__file__), "..", "static")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
@app.get("/", include_in_schema=False)
def root():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(jobs.router)
app.include_router(websocket.router)


@app.get("/auth/demo-token")
def demo_token(user_id: str):
    token = create_access_token(user_id=user_id)
    return {"access_token": token, "token_type": "bearer"}
