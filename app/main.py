from __future__ import annotations

from dotenv import load_dotenv
load_dotenv()  # ✅ MUST BE FIRST (fix for GROQ 401)

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from sqlalchemy import text
from structlog import get_logger

from app.api.routes.chat import router as chat_router
from app.api.routes.progress import router as progress_router
from app.api.routes.quizzes import router as quizzes_router
from app.api.routes.health import router as health_router
from app.api.routes.documents import router as documents_router
from app.api.routes.summaries import router as summaries_router

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.core.middleware import RequestContextLogMiddleware
from app.core.rate_limit import limiter
from app.db.base import Base
from app.db.session import engine
from app import models  # noqa: F401

# logging setup
configure_logging()
logger = get_logger(__name__)

# settings AFTER dotenv load
settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    if settings.auto_create_tables:
        async with engine.begin() as connection:
            await connection.execute(text('CREATE EXTENSION IF NOT EXISTS "vector"'))
            await connection.run_sync(Base.metadata.create_all)

        logger.info("database.tables_ready")

    yield

    await engine.dispose()


app = FastAPI(
    title=settings.app_name,
    debug=settings.app_debug,
    version=settings.app_version,
    lifespan=lifespan,
)

# rate limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# middleware
app.add_middleware(RequestContextLogMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.backend_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# routers
app.include_router(health_router)
app.include_router(documents_router)
app.include_router(chat_router)
app.include_router(quizzes_router)
app.include_router(summaries_router)
app.include_router(progress_router)