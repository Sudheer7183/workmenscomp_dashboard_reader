"""
AuditAI · Premium Variance Parser
===================================
Actual header row 9:
  Provider|Policyholder|Policy Number|Policy Effective Date|Policy Expiration Date|
  Cancellation Date|Policy Status|Policy Premium as Written (Full Term)|
  Actual Premium to Date|Estimated Premium to End Date|Variance|
  Actual Premium as % of Estimated Premium to End Date

Policies are auto-created on first encounter (lookup_or_create_policy), so
uploading this file seeds the ``auditai.policies`` table — no manual DB prep
is required before the first upload.
"""
from __future__ import annotations
import logging
from datetime import date
from decimal import Decimal
from typing import Optional

import asyncpg
import openpyxl

from .base import (
    ParseError, col_map, find_col, find_header_row,
    coerce_decimal, coerce_date, normalise,
    lookup_or_create_policy,
)

logger = logging.getLogger(__name__)

# "actual premium to date" only in real header, not title rows
_REQUIRED_KEYWORDS = ["actual premium to date", "policy number"]

_COL_POLICYHOLDER = ("policyholder", "insured", "insured name")
_COL_POLICY_NUM   = ("policy number", "policy #", "policy no")
_COL_EFF_DATE     = ("policy effective date", "effective date", "eff date")
_COL_EXP_DATE     = ("policy expiration date", "expiration date", "exp date")
_COL_CANCEL_DATE  = ("cancellation date", "cancel date")
_COL_STATUS       = ("policy status", "status")
_COL_PREMIUM_WR   = ("policy premium as written", "premium as written", "premium written")
_COL_ACTUAL       = ("actual premium to date", "actual premium")
_COL_EST          = ("estimated premium to end date", "estimated premium to  end date",
                     "est premium to end", "estimated premium")
_COL_VARIANCE_PCT = ("actual premium as % of estimated premium to end date",
                     "actual premium as % of estimated", "% of estimated", "variance pct",
                     "variance %", "actual premium as %")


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
        raise ValueError(f"[premium_var] {exc}") from exc

    cmap = col_map(ws, header_row)
    logger.debug("[premium_var] columns: %s", list(cmap.keys()))

    col_policyholder = find_col(cmap, *_COL_POLICYHOLDER)
    col_policy       = find_col(cmap, *_COL_POLICY_NUM)
    col_eff          = find_col(cmap, *_COL_EFF_DATE)
    col_exp          = find_col(cmap, *_COL_EXP_DATE)
    col_cancel       = find_col(cmap, *_COL_CANCEL_DATE)
    col_status       = find_col(cmap, *_COL_STATUS)
    col_premium_wr   = find_col(cmap, *_COL_PREMIUM_WR)
    col_actual       = find_col(cmap, *_COL_ACTUAL)
    col_est          = find_col(cmap, *_COL_EST)
    col_var_pct      = find_col(cmap, *_COL_VARIANCE_PCT)

    if None in (col_policy, col_actual, col_est):
        raise ValueError(
            f"[premium_var] Missing required columns (policy number, actual premium, "
            f"estimated premium). Found: {list(cmap.keys())}"
        )

    rows_ingested = rows_failed = 0
    errors: list[dict] = []
    _policy_cache: dict[str, int] = {}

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
        actual        = coerce_decimal(_get(col_actual))
        est           = coerce_decimal(_get(col_est))
        var_pct       = coerce_decimal(_get(col_var_pct))

        if actual is None or est is None:
            errors.append(
                ParseError(
                    row=row_idx,
                    error="Missing actual or estimated premium",
                    raw={"policy_number": policy_number},
                ).to_dict()
            )
            rows_failed += 1
            continue

        # ── Auto-create policy when it doesn't exist yet ──────────────────
        if policy_number not in _policy_cache:
            try:
                ph_name   = str(_get(col_policyholder) or "").strip() or None
                eff_date  = coerce_date(_get(col_eff))
                exp_date  = coerce_date(_get(col_exp))
                can_date  = coerce_date(_get(col_cancel))
                status    = str(_get(col_status) or "").strip() or None
                prem_wr   = coerce_decimal(_get(col_premium_wr))

                _policy_cache[policy_number] = await lookup_or_create_policy(
                    conn, policy_number, carrier_id,
                    policyholder_name=ph_name,
                    effective_date=eff_date,
                    expiration_date=exp_date,
                    cancellation_date=can_date,
                    policy_status=status,
                    premium_written=prem_wr,
                )
            except Exception as exc:
                logger.error("[premium_var] row %d policy upsert failed: %s", row_idx, exc)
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
                INSERT INTO auditai.premium_variance
                    (policy_id, ingestion_run_id, as_of_date,
                     actual_premium, est_premium_end, variance_pct)
                VALUES ($1,$2,$3,$4,$5,$6)
                ON CONFLICT (policy_id, ingestion_run_id) DO UPDATE
                    SET actual_premium  = EXCLUDED.actual_premium,
                        est_premium_end = EXCLUDED.est_premium_end,
                        variance_pct    = EXCLUDED.variance_pct
                """,
                policy_id, run_id, as_of_date, actual, est, var_pct,
            )
            rows_ingested += 1
        except Exception as exc:
            logger.warning("[premium_var] row %d DB insert failed: %s", row_idx, exc)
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
