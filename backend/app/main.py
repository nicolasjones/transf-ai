"""
app/main.py — FastAPI application.

Incluye:
  - Rate limiting global con slowapi
  - Middleware de seguridad (headers, CORS)
  - Logging estructurado
  - Health check con estado de dependencias
  - Spec OpenAPI auto-generado desde el código (alineado con spec/openapi.yaml)
"""

import os
import structlog
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.core.security import (
    limiter,
    rate_limit_exceeded_handler,
    add_security_headers,
)
from app.api.v1.router import api_router
from app.core.database import engine, check_db_health
from app.models.db import Base

logger = structlog.get_logger()


# ─── Lifecycle ────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup y shutdown de la aplicación."""
    # Startup
    logger.info("app_starting", environment=os.getenv("ENVIRONMENT", "development"))

    # Crear tablas si no existen (en dev — en prod usa Alembic)
    if os.getenv("ENVIRONMENT") != "production":
        Base.metadata.create_all(bind=engine)
        logger.info("db_tables_created")

    logger.info("app_ready")
    yield

    # Shutdown
    logger.info("app_shutting_down")


# ─── App ──────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="Transf-AI API",
    version="1.0.0",
    description="API de diagnóstico empresarial impulsada por IA.",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)


# ─── Rate Limiter ─────────────────────────────────────────────────────────────

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)


# ─── CORS ─────────────────────────────────────────────────────────────────────

cors_origins = os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in cors_origins],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
    expose_headers=["X-RateLimit-Limit", "X-RateLimit-Remaining", "X-RateLimit-Reset"],
)


# ─── Security headers middleware ──────────────────────────────────────────────

app.middleware("http")(add_security_headers)


# ─── Logging middleware ───────────────────────────────────────────────────────

@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Loggea cada request con método, path y status code."""
    import time
    start = time.time()
    response = await call_next(request)
    elapsed_ms = int((time.time() - start) * 1000)

    logger.info(
        "http_request",
        method=request.method,
        path=request.url.path,
        status=response.status_code,
        elapsed_ms=elapsed_ms,
        ip=request.client.host if request.client else None,
    )
    return response


# ─── Global error handler ─────────────────────────────────────────────────────

@app.exception_handler(Exception)
async def global_error_handler(request: Request, exc: Exception):
    """Captura errores no manejados, los loggea y devuelve 500 genérico."""
    logger.error(
        "unhandled_error",
        path=request.url.path,
        error=str(exc),
        error_type=type(exc).__name__,
        exc_info=True,
    )
    return JSONResponse(
        status_code=500,
        content={
            "code": "INTERNAL_ERROR",
            "message": "Error interno. El equipo fue notificado automáticamente.",
        }
    )


# ─── Routers ──────────────────────────────────────────────────────────────────

app.include_router(api_router, prefix="/api/v1")


# ─── Health check ─────────────────────────────────────────────────────────────

@app.get("/api/v1/health", tags=["Sistema"])
async def health_check():
    """
    Verifica el estado de todas las dependencias.
    Usado por el deploy script y el monitoring.
    """
    import redis as redis_lib

    status = {"status": "ok", "version": "1.0.0"}

    # Database
    try:
        db_ok = await check_db_health()
        status["database"] = "ok" if db_ok else "error"
    except Exception as e:
        status["database"] = f"error: {str(e)[:50]}"

    # Redis
    try:
        redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
        r = redis_lib.from_url(redis_url, socket_connect_timeout=2)
        r.ping()
        status["redis"] = "ok"
    except Exception as e:
        status["redis"] = f"error: {str(e)[:50]}"

    # Vector store
    try:
        from app.core.vector_store import get_vector_store
        vs = get_vector_store()
        await vs.health_check()
        status["vector_store"] = "ok"
    except Exception as e:
        status["vector_store"] = f"error: {str(e)[:50]}"

    # Si alguna dependencia crítica falla, devolver 503
    critical = ["database", "redis"]
    if any(status.get(dep, "").startswith("error") for dep in critical):
        status["status"] = "degraded"
        return JSONResponse(status_code=503, content=status)

    return status
