from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request

from jobfeed.feed import load, search


_JOBS_PATH = Path(__file__).resolve().parent / "data" / "jobs.json"


@asynccontextmanager
async def lifespan(app):
    app.state.jobs = load(_JOBS_PATH)
    yield


app = FastAPI(lifespan=lifespan)


@app.get("/jobs")
def jobs(request: Request, city: str | None = None, q: str | None = None, fresher_only: bool = True):
    return search(request.app.state.jobs, city=city, role_contains=q, fresher_only=fresher_only)
