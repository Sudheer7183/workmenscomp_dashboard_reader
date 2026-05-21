"""
AuditAI · Ingestion Schemas
==============================
Request/response models for the file ingestion pipeline:
  - Upload a SmartPay report file  → creates an ingestion_run row
  - List / get ingestion runs      → shows status, row counts, errors
  - Worker callback to update run status after processing
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Optional
from app.schemas import APIModel, PaginatedResponse

# Valid SmartPay file types (matches ingestion_runs.file_type CHECK constraint)
FILE_TYPES = {
    "premium_var",
    "payroll_var_policy",
    "payroll_var_class",
    "zero_payroll",
    "missing_payroll",
}

RUN_STATUSES = {"pending", "processing", "complete", "failed"}


# ---------------------------------------------------------------------------
# Upload request  (multipart/form-data handled by FastAPI UploadFile)
# The metadata fields below are posted alongside the file.
# ---------------------------------------------------------------------------

class IngestionUploadMeta(APIModel):
    """
    JSON/form metadata POSTed with the file upload.
    carrier_id and file_type are required; run_date is the "Run Through"
    date parsed from the report header (caller should supply this).
    """
    carrier_id: int
    file_type:  str     # must be one of FILE_TYPES
    run_date:   date    # "Run Through" date from the SmartPay report header


# ---------------------------------------------------------------------------
# Ingestion run (row in ingestion_runs table)
# ---------------------------------------------------------------------------

class IngestionRunOut(APIModel):
    run_id:             int
    file_type:          str
    original_filename:  Optional[str]
    run_date:           date
    status:             str             # pending | processing | complete | failed
    rows_ingested:      Optional[int]
    rows_failed:        Optional[int]
    error_detail:       Optional[Any]   # JSONB — pass through as-is
    triggered_by:       Optional[str]   # user_id UUID
    run_at:             datetime
    completed_at:       Optional[datetime]
    carrier_id:         Optional[int]   # from context (not on table directly, added by query)


class IngestionRunListResponse(PaginatedResponse):
    items: list[IngestionRunOut]


# ---------------------------------------------------------------------------
# Worker status callback  (PATCH /ingestion/runs/{run_id}/status)
# Called by the Celery/ARQ worker to update the run after processing.
# ---------------------------------------------------------------------------

class IngestionStatusUpdate(APIModel):
    status:         str             # "processing" | "complete" | "failed"
    rows_ingested:  Optional[int]   = None
    rows_failed:    Optional[int]   = None
    error_detail:   Optional[Any]   = None  # structured error log per failed row


# ---------------------------------------------------------------------------
# Upload response  (returned immediately after file is accepted)
# ---------------------------------------------------------------------------

class IngestionUploadResponse(APIModel):
    run_id:     int
    status:     str     # always "pending" on initial creation
    message:    str     # human-readable confirmation
