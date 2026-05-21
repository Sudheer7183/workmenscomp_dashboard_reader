"""
AuditAI · Missing Payroll Parser
==================================
Actual header row 5:
  Insured Name|Policy Number|Policy Effective Date|Policy Expiration Date|
  Carrier Name|Check Date|Days Since Report Date|Notice Instance|
  Payroll Vendor|SPRS Enabled|Payment Cycle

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
    lookup_or_create_policy,
)

logger = logging.getLogger(__name__)

_REQUIRED_KEYWORDS = ["days since report date", "policy number"]

_COL_INSURED     = ("insured name", "insured", "policyholder")
_COL_POLICY_NUM  = ("policy number", "policy #", "policy no")
_COL_EFF_DATE    = ("policy effective date", "effective date", "eff date")
_COL_EXP_DATE    = ("policy expiration date", "expiration date", "exp date")
_COL_CHECK_DATE  = ("check date", "expected date", "due date", "pay date")
_COL_DAYS_DUE    = ("days since report date", "days since due", "days overdue", "days")
_COL_NOTICE      = ("notice instance", "notice #", "notice no", "notice")
_COL_VENDOR      = ("payroll vendor", "vendor")
_COL_SPRS        = ("sprs enabled", "sprs", "sprs?")
_COL_PAY_CYCLE   = ("payment cycle", "pay cycle", "frequency", "cycle")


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
        raise ValueError(f"[missing_payroll] {exc}") from exc

    cmap = col_map(ws, header_row)
    logger.debug("[missing_payroll] columns: %s", list(cmap.keys()))

    col_insured  = find_col(cmap, *_COL_INSURED)
    col_policy   = find_col(cmap, *_COL_POLICY_NUM)
    col_eff      = find_col(cmap, *_COL_EFF_DATE)
    col_exp      = find_col(cmap, *_COL_EXP_DATE)
    col_check_dt = find_col(cmap, *_COL_CHECK_DATE)
    col_days     = find_col(cmap, *_COL_DAYS_DUE)
    col_notice   = find_col(cmap, *_COL_NOTICE)
    col_vendor   = find_col(cmap, *_COL_VENDOR)
    col_sprs     = find_col(cmap, *_COL_SPRS)
    col_cycle    = find_col(cmap, *_COL_PAY_CYCLE)

    if None in (col_policy, col_check_dt, col_days):
        raise ValueError(
            f"[missing_payroll] Missing required columns (policy number, check date, days). "
            f"Found: {list(cmap.keys())}"
        )

    _policy_cache: dict[str, int] = {}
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

        policy_number  = str(raw_policy).strip()
        check_date     = coerce_date(_get(col_check_dt))
        raw_days       = _get(col_days)
        raw_notice     = _get(col_notice)
        vendor         = str(_get(col_vendor) or "").strip() or None
        sprs_enabled   = coerce_bool(_get(col_sprs)) if col_sprs else False
        payment_cycle  = str(_get(col_cycle) or "").strip() or None

        if check_date is None:
            errors.append(
                ParseError(
                    row=row_idx,
                    error="Invalid or missing check_date",
                    raw={"policy_number": policy_number},
                ).to_dict()
            )
            rows_failed += 1
            continue

        try:
            days_since_due  = int(float(str(raw_days).strip())) if raw_days is not None else 0
        except (ValueError, TypeError):
            days_since_due  = 0
        try:
            notice_instance = int(float(str(raw_notice).strip())) if raw_notice is not None else 0
        except (ValueError, TypeError):
            notice_instance = 0

        # ── Auto-create policy when it doesn't exist yet ──────────────────
        if policy_number not in _policy_cache:
            try:
                insured  = str(_get(col_insured) or "").strip() or None
                eff_date = coerce_date(_get(col_eff))
                exp_date = coerce_date(_get(col_exp))

                _policy_cache[policy_number] = await lookup_or_create_policy(
                    conn, policy_number, carrier_id,
                    policyholder_name=insured,
                    effective_date=eff_date,
                    expiration_date=exp_date,
                )
            except Exception as exc:
                logger.error(
                    "[missing_payroll] row %d policy upsert failed: %s", row_idx, exc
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

        try:
            await conn.execute(
                """
                INSERT INTO auditai.missing_payroll
                    (policy_id, ingestion_run_id, check_date, days_since_due,
                     notice_instance, payroll_vendor, sprs_enabled, payment_cycle)
                VALUES ($1,$2,$3,$4,$5,$6,$7,$8)
                ON CONFLICT DO NOTHING
                """,
                policy_id, run_id, check_date, days_since_due,
                notice_instance, vendor, sprs_enabled, payment_cycle,
            )
            rows_ingested += 1
        except Exception as exc:
            logger.warning("[missing_payroll] row %d: %s", row_idx, exc)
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
