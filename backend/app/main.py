import logging
import socket
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.routes import auth, levels, leaderboard, rooms, runs
from app.core.config import get_cors_origins, settings
from app.core.database import Base, engine, get_db
from app.models import Level, Player, RoomRecord, Run  # noqa: F401  ensure models registered
from app.seed import seed_if_empty

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    seed_if_empty()
    yield


app = FastAPI(title="Papibros Backend", version="0.2.0", lifespan=lifespan)

cors_origins = get_cors_origins()
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials="*" not in cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(levels.router)
app.include_router(runs.router)
app.include_router(leaderboard.router)
app.include_router(rooms.router)


@app.get("/health", tags=["ops"])
def health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        logger.warning("Healthcheck database gagal: %s", type(exc).__name__)
        return JSONResponse(
            status_code=503,
            content={"status": "degraded", "db": "error"},
        )
    return {"status": "ok", "db": "ok"}


def _lan_ipv4() -> str:
    try:
        host = socket.gethostbyname(socket.gethostname())
        if host != "127.0.0.1":
            return host
    except OSError:
        pass
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"


@app.get("/network-info", tags=["ops"])
def network_info():
    return {"host": settings.PUBLIC_HOST or _lan_ipv4()}
