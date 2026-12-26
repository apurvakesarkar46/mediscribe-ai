"""MediScribe AI FastAPI application entrypoint."""
from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import analytics_admin, auth, chat, consultations, patients, pipeline
from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.core.logging_config import configure_logging
from app.utils.seed import seed_database

settings = get_settings()
configure_logging(debug=settings.DEBUG)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings.ensure_storage_dirs()
    Base.metadata.create_all(bind=engine)
    if settings.APP_ENV != "testing":
        db = SessionLocal()
        try:
            seed_database(db)
        finally:
            db.close()
    logger.info("MediScribe AI backend started (env=%s)", settings.APP_ENV)
    yield
    logger.info("MediScribe AI backend shutting down.")


app = FastAPI(
    title="MediScribe AI API",
    description=(
        "Multilingual AI-Powered Clinical Documentation & OPD Intelligence Platform "
        "with integrated Clinical Documentation Chatbot Assistant."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(_request: Request, exc: Exception):
    logger.exception("Unhandled exception: %s", type(exc).__name__)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred. Please try again."},
    )


@app.get("/api/health", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "service": settings.APP_NAME,
        "env": settings.APP_ENV,
        "llm_provider": settings.LLM_PROVIDER,
        "asr_provider": settings.ASR_PROVIDER,
        "chatbot_enabled": settings.CHATBOT_ENABLED,
    }


app.include_router(auth.router, prefix="/api")
app.include_router(patients.router, prefix="/api")
app.include_router(consultations.router, prefix="/api")
app.include_router(pipeline.router, prefix="/api")
app.include_router(analytics_admin.router, prefix="/api")
app.include_router(chat.router, prefix="/api")
