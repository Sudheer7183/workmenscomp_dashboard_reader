"""
AuditAI · FastAPI Application Entry Point
=========================================
Workers' Comp Audit Management Platform
SmartPay Integration — 5 Ingestion Domains
"""

from contextlib import asynccontextmanager
# from app.routers import dashboard, ingestion, policies
from app.routers import dashboard,ingestion,policies
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import asyncpg
import logging
import os

from app.database import create_pool, close_pool
from app.routers import reference

logger = logging.getLogger(__name__)

CORS_ORIGINS = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:3000,http://localhost:5173",
).split(",")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up — creating DB connection pool...")
    app.state.pool = await create_pool()
    yield
    logger.info("Shutting down — closing DB connection pool...")
    await close_pool(app.state.pool)


app = FastAPI(
    title="AuditAI API",
    description=(
        "REST API for the AuditAI Workers' Comp Audit Management Platform. "
        "Serves dashboard KPIs, policy lists, policy detail tabs (premium variance, "
        "payroll variance, class-code breakdown, payroll reports, AI analysis), "
        "file ingestion pipeline control, and reference data endpoints."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(asyncpg.PostgresError)
async def postgres_error_handler(request: Request, exc: asyncpg.PostgresError):
    logger.error("Database error on %s: %s", request.url, exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "A database error occurred. Please try again later."},
    )


API_PREFIX = "/api/v1"

app.include_router(dashboard.router, prefix=API_PREFIX)
app.include_router(policies.router,  prefix=API_PREFIX)
app.include_router(ingestion.router, prefix=API_PREFIX)
app.include_router(reference.router, prefix=API_PREFIX)


@app.get("/health", tags=["ops"])
async def health_check(request: Request):
    """Liveness probe — verifies DB connectivity."""
    try:
        async with request.app.state.pool.acquire() as conn:
            await conn.fetchval("SELECT 1")
        return {"status": "ok", "db": "connected"}
    except Exception as exc:
        logger.error("Health check failed: %s", exc)
        return JSONResponse(status_code=503, content={"status": "degraded", "db": "unreachable"})
