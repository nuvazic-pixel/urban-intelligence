from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import time

from app.api.routes import router
from app.core.config import get_settings
from app.core.logging import setup_logging, logger
from app.db.database import Base, engine, SessionLocal, init_postgis
from app.models.zone import Zone, PipelineRun  # noqa: F401 — ensure models registered

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging(debug=settings.debug)
    logger.info("startup", app=settings.app_name, version=settings.app_version)

    # Init DB
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        init_postgis(db)
    finally:
        db.close()

    yield
    logger.info("shutdown")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Urban infrastructure scoring platform — pipeline + API + decisions",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    duration = round((time.perf_counter() - start) * 1000, 2)
    logger.info("request", method=request.method, path=request.url.path,
                status=response.status_code, duration_ms=duration)
    return response


app.include_router(router, prefix="/api")


@app.get("/")
def root():
    return {
        "app": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
        "health": "/api/health",
    }
