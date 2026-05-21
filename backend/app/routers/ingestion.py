"""
AuditAI · Ingestion Router
============================
Controls the SmartPay file ingestion pipeline.

Five file types correspond to the five SmartPay report sheets:
  premium_var          → premium_variance table
  payroll_var_policy   → payroll_variance_policy table
  payroll_var_class    → payroll_variance_class table
  zero_payroll         → zero_payroll table
  missing_payroll      → missing_payroll table

Endpoints
---------
POST   /ingestion/upload              → Accept file upload, parse immediately, insert rows,
                                        and return final status (complete / failed).
                                        No Redis / Celery required.
GET    /ingestion/runs                → List ingestion runs (filterable by carrier, file_type, status)
GET    /ingestion/runs/{run_id}       → Get single run status + error detail
PATCH  /ingestion/runs/{run_id}/status → Manual status override (admin / testing)
DELETE /ingestion/runs/{run_id}       → Soft-cancel a pending run (sets status='failed')
"""

import json
import os
import uuid
import logging
from datetime import date
from typing import Optional

from fastapi import APIRouter, HTTPException, Query, UploadFile, File, Form
import asyncpg

from app.dependencies import ConnDep, PageDep
from app.schemas.ingestion import (
    FILE_TYPES, RUN_STATUSES,
    IngestionUploadResponse,
    IngestionRunOut, IngestionRunListResponse,
    IngestionStatusUpdate,
)
from app.parsers import PARSER_MAP

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/ingestion", tags=["Ingestion"])

UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", "/tmp/auditai_uploads")


# ---------------------------------------------------------------------------
# Helper: mark a run as failed with a message
# ---------------------------------------------------------------------------

async def _fail_run(conn: asyncpg.Connection, run_id: int, reason: str) -> None:
    await conn.execute(
        """
        UPDATE auditai.ingestion_runs
        SET  status       = 'failed',
             error_detail = $2::jsonb,
             completed_at = now()
        WHERE run_id = $1
        """,
        run_id,
        json.dumps([{"error": reason}]),
    )


# ---------------------------------------------------------------------------
# Helper: fetch a run row as IngestionRunOut
# ---------------------------------------------------------------------------

async def _fetch_run(conn: asyncpg.Connection, run_id: int) -> IngestionRunOut:
    row = await conn.fetchrow(
        """
        SELECT
            ir.run_id,
            ir.file_type,
            ir.original_filename,
            ir.run_date,
            ir.status,
            ir.rows_ingested,
            ir.rows_failed,
            ir.error_detail,
            ir.triggered_by::TEXT,
            ir.run_at,
            ir.completed_at,
            NULL::BIGINT AS carrier_id
        FROM auditai.ingestion_runs ir
        WHERE ir.run_id = $1
        """,
        run_id,
    )
    if row is None:
        raise HTTPException(status_code=404, detail=f"Ingestion run {run_id} not found.")
    return IngestionRunOut(**dict(row))


# ---------------------------------------------------------------------------
# POST /ingestion/upload
# ---------------------------------------------------------------------------

@router.post(
    "/upload",
    response_model=IngestionRunOut,
    status_code=200,
    summary="Upload and immediately ingest a SmartPay report file",
)
async def upload_smartpay_file(
    conn:         ConnDep,
    file:         UploadFile = File(..., description="SmartPay XLSX report file"),
    carrier_id:   int        = Form(..., description="Carrier the file belongs to"),
    file_type:    str        = Form(..., description="One of: " + ", ".join(sorted(FILE_TYPES))),
    run_date:     date       = Form(..., description="Report 'Run Through' date from the file header"),
    triggered_by: Optional[str] = Form(None, description="User UUID who triggered the upload"),
):
    """
    Accepts a SmartPay XLSX upload and synchronously:

    1. Validates ``file_type`` and looks up ``carrier_id`` / ``triggered_by``.
    2. Saves the file to disk (``UPLOAD_DIR`` env var; defaults to ``/tmp/auditai_uploads``).
    3. Creates an **ingestion_runs** row with ``status='processing'``.
    4. Calls the appropriate sheet parser which reads the XLSX and bulk-inserts
       rows into the target fact table, collecting per-row errors.
    5. Updates the run to ``status='complete'`` (or ``'failed'`` on hard error),
       storing ``rows_ingested``, ``rows_failed``, and any ``error_detail``.
    6. Returns the final **ingestion_runs** record so the caller has full
       visibility in a single round-trip — no polling required.
    """

    # ── Validate file_type ─────────────────────────────────────────────────
    if file_type not in FILE_TYPES:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid file_type '{file_type}'. Must be one of: {sorted(FILE_TYPES)}",
        )

    # ── Validate carrier exists ────────────────────────────────────────────
    carrier_exists = await conn.fetchval(
        "SELECT 1 FROM auditai.carriers WHERE carrier_id = $1 AND deleted_at IS NULL",
        carrier_id,
    )
    if not carrier_exists:
        raise HTTPException(status_code=404, detail=f"Carrier {carrier_id} not found.")

    # ── Validate user if provided ──────────────────────────────────────────
    if triggered_by:
        user_exists = await conn.fetchval(
            "SELECT 1 FROM auditai.users WHERE user_id = $1 AND is_active = TRUE",
            triggered_by,
        )
        if not user_exists:
            raise HTTPException(status_code=404, detail=f"User {triggered_by} not found.")

    # ── Persist file to disk ───────────────────────────────────────────────
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    safe_name = f"{uuid.uuid4()}_{file.filename}"
    file_path = os.path.join(UPLOAD_DIR, safe_name)
    try:
        contents = await file.read()
        with open(file_path, "wb") as fh:
            fh.write(contents)
        logger.info("Saved upload to %s (%d bytes)", file_path, len(contents))
    except Exception as exc:
        logger.error("Failed to save uploaded file: %s", exc)
        raise HTTPException(status_code=500, detail="Failed to save uploaded file.")

    # ── Create ingestion_runs row — immediately mark as 'processing' ───────
    run_id: int = await conn.fetchval(
        """
        INSERT INTO auditai.ingestion_runs
            (file_type, original_filename, run_date, status, triggered_by)
        VALUES
            ($1, $2, $3, 'processing', $4)
        RETURNING run_id
        """,
        file_type,
        file.filename,
        run_date,
        triggered_by,
    )
    logger.info(
        "Ingestion run #%d created — file_type=%s carrier_id=%d path=%s",
        run_id, file_type, carrier_id, file_path,
    )

    # ── Parse and ingest ───────────────────────────────────────────────────
    parser_fn = PARSER_MAP[file_type]
    try:
        rows_ingested, rows_failed, error_detail = await parser_fn(
            conn, file_path, carrier_id, run_id, run_date
        )
    except Exception as exc:
        # Hard failure (bad file format, unreadable XLSX, missing required columns, …)
        logger.error("Ingestion run #%d hard failure: %s", run_id, exc, exc_info=True)
        await _fail_run(conn, run_id, str(exc))
        return await _fetch_run(conn, run_id)

    # ── Update run with final counts ───────────────────────────────────────
    final_status = "complete" if rows_failed == 0 else (
        "failed" if rows_ingested == 0 else "complete"
        # Partial success (some rows ok, some failed) → 'complete' with errors recorded
    )

    error_json = json.dumps(error_detail) if error_detail else None

    await conn.execute(
        """
        UPDATE auditai.ingestion_runs
        SET
            status        = $2,
            rows_ingested = $3,
            rows_failed   = $4,
            error_detail  = $5::jsonb,
            completed_at  = now()
        WHERE run_id = $1
        """,
        run_id,
        final_status,
        rows_ingested,
        rows_failed,
        error_json,
    )

    logger.info(
        "Ingestion run #%d → %s  (ingested=%d  failed=%d)",
        run_id, final_status, rows_ingested, rows_failed,
    )

    return await _fetch_run(conn, run_id)


# ---------------------------------------------------------------------------
# GET /ingestion/runs
# ---------------------------------------------------------------------------

@router.get(
    "/runs",
    response_model=IngestionRunListResponse,
    summary="List ingestion runs",
)
async def list_ingestion_runs(
    conn:        ConnDep,
    pagination:  PageDep,
    carrier_id:  Optional[int] = Query(None),
    file_type:   Optional[str] = Query(None),
    status:      Optional[str] = Query(None, description="pending|processing|complete|failed"),
):
    """
    Returns a paginated list of ingestion runs, optionally filtered by
    carrier, file_type, and status. Most recent runs first.
    """
    conditions: list[str] = []
    params: list = []
    idx = 1

    if file_type:
        if file_type not in FILE_TYPES:
            raise HTTPException(status_code=422, detail=f"Unknown file_type: {file_type}")
        conditions.append(f"ir.file_type = ${idx}")
        params.append(file_type); idx += 1

    if status:
        if status not in RUN_STATUSES:
            raise HTTPException(status_code=422, detail=f"Unknown status: {status}")
        conditions.append(f"ir.status = ${idx}")
        params.append(status); idx += 1

    if carrier_id is not None:
        conditions.append(f"ir.carrier_id = ${idx}")
        params.append(carrier_id); idx += 1

    where_sql = ("WHERE " + " AND ".join(conditions)) if conditions else ""

    total = await conn.fetchval(
        f"SELECT COUNT(*) FROM auditai.ingestion_runs ir {where_sql}", *params
    )

    rows = await conn.fetch(
        f"""
        SELECT
            ir.run_id,
            ir.file_type,
            ir.original_filename,
            ir.run_date,
            ir.status,
            ir.rows_ingested,
            ir.rows_failed,
            ir.error_detail,
            ir.triggered_by::TEXT,
            ir.run_at,
            ir.completed_at,
            NULL::BIGINT AS carrier_id
        FROM auditai.ingestion_runs ir
        {where_sql}
        ORDER BY ir.run_at DESC
        LIMIT ${idx} OFFSET ${idx+1}
        """,
        *params, pagination.limit, pagination.offset,
    )

    return IngestionRunListResponse(
        total=total,
        limit=pagination.limit,
        offset=pagination.offset,
        items=[IngestionRunOut(**dict(r)) for r in rows],
    )


# ---------------------------------------------------------------------------
# GET /ingestion/runs/{run_id}
# ---------------------------------------------------------------------------

@router.get(
    "/runs/{run_id}",
    response_model=IngestionRunOut,
    summary="Get a single ingestion run by ID",
)
async def get_ingestion_run(run_id: int, conn: ConnDep):
    """
    Returns the full ingestion run record including status, row counts,
    and any structured error_detail JSONB.
    """
    return await _fetch_run(conn, run_id)


# ---------------------------------------------------------------------------
# PATCH /ingestion/runs/{run_id}/status
# ---------------------------------------------------------------------------

@router.patch(
    "/runs/{run_id}/status",
    response_model=IngestionRunOut,
    summary="Manually override ingestion run status (admin / testing)",
)
async def update_ingestion_run_status(
    run_id:  int,
    payload: IngestionStatusUpdate,
    conn:    ConnDep,
):
    """
    Allows an admin to manually update the status of a run.
    Useful for correcting stuck 'processing' runs or testing UI states.

    Valid transitions:
    - pending     → processing
    - processing  → complete | failed
    """
    if payload.status not in RUN_STATUSES:
        raise HTTPException(status_code=422, detail=f"Invalid status: {payload.status}")

    row = await conn.fetchrow(
        "SELECT status FROM auditai.ingestion_runs WHERE run_id = $1", run_id
    )
    if row is None:
        raise HTTPException(status_code=404, detail=f"Ingestion run {run_id} not found.")

    current_status = row["status"]
    VALID_TRANSITIONS = {
        "pending":    {"processing"},
        "processing": {"complete", "failed"},
    }
    allowed = VALID_TRANSITIONS.get(current_status, set())
    if payload.status not in allowed and payload.status != current_status:
        raise HTTPException(
            status_code=409,
            detail=(
                f"Cannot transition run {run_id} from '{current_status}' "
                f"to '{payload.status}'. Allowed: {allowed or {'no transitions'}}"
            ),
        )

    error_json = json.dumps(payload.error_detail) if payload.error_detail else None

    await conn.execute(
        """
        UPDATE auditai.ingestion_runs
        SET
            status        = $2,
            rows_ingested = COALESCE($3, rows_ingested),
            rows_failed   = COALESCE($4, rows_failed),
            error_detail  = COALESCE($5::jsonb, error_detail),
            completed_at  = CASE
                                WHEN $2 IN ('complete', 'failed') THEN now()
                                ELSE completed_at
                            END
        WHERE run_id = $1
        """,
        run_id,
        payload.status,
        payload.rows_ingested,
        payload.rows_failed,
        error_json,
    )

    logger.info(
        "Ingestion run %d status manually updated: %s → %s",
        run_id, current_status, payload.status,
    )

    return await _fetch_run(conn, run_id)


# ---------------------------------------------------------------------------
# DELETE /ingestion/runs/{run_id}  (soft-cancel)
# ---------------------------------------------------------------------------

@router.delete(
    "/runs/{run_id}",
    status_code=204,
    summary="Cancel a pending ingestion run",
)
async def cancel_ingestion_run(run_id: int, conn: ConnDep):
    """
    Soft-cancels a pending run by setting its status to 'failed'.
    Only 'pending' runs can be cancelled.
    """
    row = await conn.fetchrow(
        "SELECT status FROM auditai.ingestion_runs WHERE run_id = $1", run_id
    )
    if row is None:
        raise HTTPException(status_code=404, detail=f"Ingestion run {run_id} not found.")

    if row["status"] != "pending":
        raise HTTPException(
            status_code=409,
            detail=f"Only 'pending' runs can be cancelled. Current status: '{row['status']}'.",
        )

    await conn.execute(
        """
        UPDATE auditai.ingestion_runs
        SET status       = 'failed',
            error_detail = '{"reason": "cancelled_by_user"}'::jsonb,
            completed_at = now()
        WHERE run_id = $1
        """,
        run_id,
    )
