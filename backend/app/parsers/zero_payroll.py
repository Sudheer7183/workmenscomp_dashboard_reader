"""
AuditAI · Zero Payroll Parser
================================
Actual header row 7:
  Provider|Policyholder|Policy Number|Policy Effective Date|Report Date|
  Zero Payroll Reason|Other Reason|Payroll Vendor|SPRS?|Agency

Policies are auto-created on first encounter so this file can be uploaded
even when the policies table is empty.
"""
from __future__ import annotations
import logging
from datetime import date
from typing import Optional

import asyncpg
import openpyxl

from .base import (
    ParseError, col_map, find_col, find_header_row,
    coerce_date, coerce_bool, normalise,
    lookup_or_create_policy, lookup_or_create_agency,
)

logger = logging.getLogger(__name__)

_REQUIRED_KEYWORDS = ["zero payroll reason", "policy number"]

_COL_POLICYHOLDER = ("policyholder", "insured", "insured name")
_COL_POLICY_NUM   = ("policy number", "policy #", "policy no")
_COL_EFF_DATE     = ("policy effective date", "effective date", "eff date")
_COL_AGENCY       = ("agency", "agency name", "producing agency")
_COL_REPORT_DATE  = ("report date", "check date", "pay date", "period date")
_COL_ZERO_REASON  = ("zero payroll reason", "zero reason", "reason")
_COL_OTHER_RSN    = ("other reason", "other")
_COL_VENDOR       = ("payroll vendor", "vendor")
_COL_SPRS         = ("sprs?", "sprs enabled", "sprs")


async def parse_and_insert(
    conn:       asyncpg.Connection,
    file_path:  str,
    carrier_id: int,
    run_id:     int,
    as_of_date: date,
) -> tuple[int, int, list[dict]]:

    wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
    ws = wb.active
    try:
        header_row = find_header_row(ws, _REQUIRED_KEYWORDS)
    except ValueError as exc:
        raise ValueError(f"[zero_payroll] {exc}") from exc

    cmap = col_map(ws, header_row)
    logger.debug("[zero_payroll] columns: %s", list(cmap.keys()))

    col_policyholder = find_col(cmap, *_COL_POLICYHOLDER)
    col_policy       = find_col(cmap, *_COL_POLICY_NUM)
    col_eff          = find_col(cmap, *_COL_EFF_DATE)
    col_agency       = find_col(cmap, *_COL_AGENCY)
    col_report_date  = find_col(cmap, *_COL_REPORT_DATE)
    col_zero_reason  = find_col(cmap, *_COL_ZERO_REASON)
    col_other_rsn    = find_col(cmap, *_COL_OTHER_RSN)
    col_vendor       = find_col(cmap, *_COL_VENDOR)
    col_sprs         = find_col(cmap, *_COL_SPRS)

    if None in (col_policy, col_report_date, col_zero_reason):
        raise ValueError(
            f"[zero_payroll] Missing required columns (policy, report date, zero reason). "
            f"Found: {list(cmap.keys())}"
        )

    _policy_cache: dict[str, int] = {}
    _agency_cache: dict[str, Optional[int]] = {}
    rows_ingested = rows_failed = 0
    errors: list[dict] = []

    for row_idx, row in enumerate(
        ws.iter_rows(min_row=header_row + 1, values_only=True),
        start=header_row + 1,
    ):
        def _get(c):
            return row[c - 1] if (c is not None and c - 1 < len(row)) else None

        raw_policy = _get(col_policy)
        if raw_policy is None or normalise(raw_policy) in ("", "total", "totals"):
            continue

        policy_number = str(raw_policy).strip()
        report_date   = coerce_date(_get(col_report_date))
        zero_reason   = str(_get(col_zero_reason) or "").strip() or "Unknown"
        other_reason  = str(_get(col_other_rsn) or "").strip() or None
        vendor        = str(_get(col_vendor) or "").strip() or None
        sprs_enabled  = coerce_bool(_get(col_sprs)) if col_sprs else False
        agency_raw    = str(_get(col_agency) or "").strip() if col_agency else ""

        if report_date is None:
            errors.append(
                ParseError(
                    row=row_idx,
                    error="Invalid or missing report_date",
                    raw={"policy_number": policy_number},
                ).to_dict()
            )
            rows_failed += 1
            continue

        # ── Auto-create policy when it doesn't exist yet ──────────────────
        if policy_number not in _policy_cache:
            try:
                ph_name  = str(_get(col_policyholder) or "").strip() or None
                eff_date = coerce_date(_get(col_eff))

                _policy_cache[policy_number] = await lookup_or_create_policy(
                    conn, policy_number, carrier_id,
                    policyholder_name=ph_name,
                    effective_date=eff_date,
                )
            except Exception as exc:
                logger.error(
                    "[zero_payroll] row %d policy upsert failed: %s", row_idx, exc
                )
                errors.append(
                    ParseError(
                        row=row_idx,
                        error=f"Could not create/find policy '{policy_number}': {exc}",
                        raw={"policy_number": policy_number},
                    ).to_dict()
                )
                rows_failed += 1
                continue

        policy_id = _policy_cache[policy_number]

        if agency_raw not in _agency_cache:
            _agency_cache[agency_raw] = await lookup_or_create_agency(conn, agency_raw)
        agency_id = _agency_cache[agency_raw]

        try:
            await conn.execute(
                """
                INSERT INTO auditai.zero_payroll
                    (policy_id, ingestion_run_id, agency_id, report_date,
                     zero_reason, other_reason, payroll_vendor, sprs_enabled)
                VALUES ($1,$2,$3,$4,$5,$6,$7,$8)
                ON CONFLICT (policy_id, report_date, ingestion_run_id) DO UPDATE
                    SET agency_id      = COALESCE(EXCLUDED.agency_id, auditai.zero_payroll.agency_id),
                        zero_reason    = EXCLUDED.zero_reason,
                        other_reason   = EXCLUDED.other_reason,
                        payroll_vendor = EXCLUDED.payroll_vendor,
                        sprs_enabled   = EXCLUDED.sprs_enabled
                """,
                policy_id, run_id, agency_id, report_date,
                zero_reason, other_reason, vendor, sprs_enabled,
            )
            rows_ingested += 1
        except Exception as exc:
            logger.warning("[zero_payroll] row %d: %s", row_idx, exc)
            errors.append(
                ParseError(
                    row=row_idx,
                    error=str(exc),
                    raw={"policy_number": policy_number},
                ).to_dict()
            )
            rows_failed += 1

    wb.close()
    return rows_ingested, rows_failed, errors
