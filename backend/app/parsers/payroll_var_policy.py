"""
AuditAI · Payroll Variance (Class-Code Level) Parser
======================================================
Parses SmartPay «Payroll Variance by Class Code» XLSX.

Actual columns (row 5):
  Carrier | Insured | Policy Number | Effective Date | Policy Status |
  State | Class Code | Estimated Payroll | Actual Payroll As Reported |
  Actual Reported Over (Under) Estimated | Actual Reported % of Estimated |
  Actual Payroll As Classified | Actual Classified Over (Under) Estimated |
  Actual Classified % of Estimated

Policies are auto-created on first encounter so this file can be uploaded
even when the policies table is empty.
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
    lookup_or_create_policy, upsert_class_code, update_policy_state,
)

logger = logging.getLogger(__name__)

_REQUIRED_KEYWORDS = ["actual payroll as reported", "actual payroll as classified"]

_COL_INSURED       = ("insured", "policyholder", "insured name")
_COL_POLICY_NUM    = ("policy number", "policy #", "policy no", "policy")
_COL_EFF_DATE      = ("effective date", "policy effective date", "eff date")
_COL_STATUS        = ("policy status", "status")
_COL_STATE         = ("state", "st")
_COL_CLASS_CODE    = ("class code", "class cd", "wc class")
_COL_EST_PAYROLL   = ("estimated payroll", "est payroll")
_COL_ACT_RPTD      = ("actual payroll as reported", "actual reported", "as reported")
_COL_RPTD_PCT      = ("actual reported % of estimated", "reported % of est", "reported %",
                       "actual reported\n% of estimated")
_COL_ACT_CLASS     = ("actual payroll as classified", "actual classified", "as classified")
_COL_CLASS_PCT     = ("actual classified % of estimated", "classified % of est", "classified %",
                       "actual classified\n% of estimated")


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
        raise ValueError(f"[payroll_var_class] {exc}") from exc

    cmap = col_map(ws, header_row)
    logger.debug("[payroll_var_class] detected columns: %s", list(cmap.keys()))

    col_insured    = find_col(cmap, *_COL_INSURED)
    col_policy     = find_col(cmap, *_COL_POLICY_NUM)
    col_eff        = find_col(cmap, *_COL_EFF_DATE)
    col_status     = find_col(cmap, *_COL_STATUS)
    col_state      = find_col(cmap, *_COL_STATE)
    col_code       = find_col(cmap, *_COL_CLASS_CODE)
    col_est        = find_col(cmap, *_COL_EST_PAYROLL)
    col_act_rptd   = find_col(cmap, *_COL_ACT_RPTD)
    col_rptd_pct   = find_col(cmap, *_COL_RPTD_PCT)
    col_act_class  = find_col(cmap, *_COL_ACT_CLASS)
    col_class_pct  = find_col(cmap, *_COL_CLASS_PCT)

    if None in (col_policy, col_state, col_code, col_est):
        raise ValueError(
            "[payroll_var_class] Could not locate required columns "
            "(policy number, state, class code, estimated payroll). "
            f"Found headers: {list(cmap.keys())}"
        )

    _policy_cache: dict[str, int] = {}
    _class_cache:  dict[str, int] = {}
    # Track distinct states seen per policy_id for post-loop enrichment
    _policy_states: dict[int, set[str]] = {}

    rows_ingested = rows_failed = 0
    errors: list[dict] = []

    for row_idx, row in enumerate(
        ws.iter_rows(min_row=header_row + 1, values_only=True),
        start=header_row + 1,
    ):
        def _get(col_1based: Optional[int]):
            return (
                row[col_1based - 1]
                if (col_1based is not None and col_1based - 1 < len(row))
                else None
            )

        raw_policy = _get(col_policy)
        if raw_policy is None or normalise(raw_policy) in ("", "total", "totals"):
            continue

        policy_number = str(raw_policy).strip()
        raw_state     = _get(col_state)
        raw_code      = _get(col_code)

        if not raw_state or not raw_code:
            errors.append(
                ParseError(
                    row=row_idx,
                    error="Missing state or class code",
                    raw={"policy_number": policy_number},
                ).to_dict()
            )
            rows_failed += 1
            continue

        state_code = str(raw_state).strip().upper()[:2]
        code_str   = str(raw_code).strip()

        est_payroll   = coerce_decimal(_get(col_est))      or Decimal(0)
        act_rptd      = coerce_decimal(_get(col_act_rptd)) or Decimal(0)
        rptd_pct      = coerce_decimal(_get(col_rptd_pct))
        act_class     = coerce_decimal(_get(col_act_class)) or Decimal(0)
        class_pct     = coerce_decimal(_get(col_class_pct))

        # ── Auto-create policy when it doesn't exist yet ──────────────────
        if policy_number not in _policy_cache:
            try:
                insured  = str(_get(col_insured) or "").strip() or None
                eff_date = coerce_date(_get(col_eff))
                status   = str(_get(col_status) or "").strip() or None

                _policy_cache[policy_number] = await lookup_or_create_policy(
                    conn, policy_number, carrier_id,
                    policyholder_name=insured,
                    effective_date=eff_date,
                    policy_status=status,
                )
            except Exception as exc:
                logger.error(
                    "[payroll_var_class] row %d policy upsert failed: %s", row_idx, exc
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

        # Track states seen for this policy (used to enrich primary_state below)
        if policy_id not in _policy_states:
            _policy_states[policy_id] = set()
        _policy_states[policy_id].add(state_code)

        if code_str not in _class_cache:
            _class_cache[code_str] = await upsert_class_code(conn, code_str)
        class_code_id = _class_cache[code_str]

        try:
            await conn.execute(
                """
                INSERT INTO auditai.payroll_variance_class
                    (policy_id, ingestion_run_id, class_code_id, state_code, as_of_date,
                     est_payroll, actual_reported, reported_pct,
                     actual_classified, classified_pct)
                VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10)
                ON CONFLICT (policy_id, state_code, class_code_id, ingestion_run_id) DO UPDATE
                    SET est_payroll       = EXCLUDED.est_payroll,
                        actual_reported   = EXCLUDED.actual_reported,
                        reported_pct      = EXCLUDED.reported_pct,
                        actual_classified = EXCLUDED.actual_classified,
                        classified_pct    = EXCLUDED.classified_pct
                """,
                policy_id, run_id, class_code_id, state_code, as_of_date,
                est_payroll, act_rptd, rptd_pct, act_class, class_pct,
            )
            rows_ingested += 1
        except Exception as exc:
            logger.warning("[payroll_var_class] row %d DB error: %s", row_idx, exc)
            errors.append(
                ParseError(
                    row=row_idx,
                    error=str(exc),
                    raw={"policy_number": policy_number, "code": code_str},
                ).to_dict()
            )
            rows_failed += 1

    # ── Enrich primary_state / multi_state on all touched policies ────────
    for pid, states in _policy_states.items():
        try:
            await update_policy_state(conn, pid, states)
        except Exception as exc:
            logger.warning("[payroll_var_class] state enrichment failed for policy_id=%d: %s", pid, exc)

    wb.close()
    return rows_ingested, rows_failed, errors
