"""
AuditAI · Base Parser
======================
Shared utilities used by all five SmartPay sheet parsers:

  - ``normalise``                – strip + lowercase + squash whitespace for fuzzy column matching
  - ``find_header_row``          – scans the worksheet to locate the actual column-header row
                                   (SmartPay files have 2-4 metadata rows before the real header)
  - ``col_map``                  – builds a {normalised_alias → column_index} dict from the header row
  - ``coerce_decimal``           – safely converts a cell value to Decimal / None
  - ``coerce_date``              – safely converts a cell value to datetime.date / None
  - ``coerce_bool``              – maps "Y"/"yes"/"1"/True → True, everything else → False
  - ``parse_policyholder_name``  – splits "Legal Name DBA: Trade Name" into (legal_name, dba_name)
  - ``upsert_policyholder``      – DB upsert for auditai.policyholders, returns policyholder_id
  - ``lookup_policy``            – DB query: policy_number × carrier_id → policy_id (or None)
  - ``lookup_or_create_policy``  – lookup_policy + auto-creates the row when absent
  - ``upsert_class_code``        – DB upsert for auditai.class_codes, returns class_code_id
  - ``lookup_or_create_agency``  – DB query/insert for auditai.agencies, returns agency_id
  - ``ParseError``               – structured per-row error collected during ingestion
"""

from __future__ import annotations

import re
import logging
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any, Optional

import asyncpg
import openpyxl
from openpyxl.worksheet.worksheet import Worksheet

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Text normalisation helpers
# ---------------------------------------------------------------------------

_WS = re.compile(r"\s+")


def normalise(text: Any) -> str:
    """Lowercase, strip, collapse inner whitespace.  Returns '' for None/non-str."""
    if text is None:
        return ""
    return _WS.sub(" ", str(text).strip()).lower()


def col_map(ws: Worksheet, header_row: int) -> dict[str, int]:
    """
    Return {normalised_header: 1-based column index} for every non-empty
    cell in *header_row*.
    """
    mapping: dict[str, int] = {}
    for cell in ws[header_row]:
        key = normalise(cell.value)
        if key:
            mapping[key] = cell.column
    return mapping


def find_col(mapping: dict[str, int], *aliases: str) -> Optional[int]:
    """
    Search *mapping* for the first alias that appears as a substring of any key.
    Returns the column index (1-based) or None if not found.
    """
    for alias in aliases:
        alias_norm = normalise(alias)
        # Exact match first
        if alias_norm in mapping:
            return mapping[alias_norm]
        # Substring match
        for key, idx in mapping.items():
            if alias_norm in key:
                return idx
    return None


# ---------------------------------------------------------------------------
# Header-row detection
# ---------------------------------------------------------------------------

def find_header_row(
    ws: Worksheet,
    required_keywords: list[str],
    max_scan_rows: int = 20,
) -> int:
    """
    Scan up to *max_scan_rows* rows and return the 1-based row number where
    at least one of *required_keywords* appears as a substring of any cell
    (case-insensitive).

    Raises ValueError if no matching row is found.
    """
    norm_keywords = [normalise(k) for k in required_keywords]
    for row_idx in range(1, max_scan_rows + 1):
        row_values = [normalise(cell.value) for cell in ws[row_idx]]
        for kw in norm_keywords:
            if any(kw in v for v in row_values):
                return row_idx
    raise ValueError(
        f"Could not find header row containing any of {required_keywords!r} "
        f"within the first {max_scan_rows} rows."
    )


# ---------------------------------------------------------------------------
# Type coercions
# ---------------------------------------------------------------------------

def coerce_decimal(value: Any) -> Optional[Decimal]:
    """Convert cell value to Decimal; return None for blank/NA/non-numeric."""
    if value is None:
        return None
    s = str(value).strip().replace(",", "")
    if s in ("", "NA", "N/A", "-", "n/a"):
        return None
    # Strip trailing % — SmartPay sometimes uses percent strings
    if s.endswith("%"):
        try:
            return Decimal(s[:-1]) / Decimal("100")
        except InvalidOperation:
            return None
    try:
        return Decimal(s)
    except InvalidOperation:
        return None


def coerce_date(value: Any) -> Optional[date]:
    """Convert cell value to date.  Accepts datetime, date, or common string formats."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    s = str(value).strip()
    for fmt in ("%m/%d/%Y", "%Y-%m-%d", "%m-%d-%Y", "%m/%d/%y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    return None


def coerce_bool(value: Any) -> bool:
    """Map truthy strings / booleans → True; everything else → False."""
    if value is None:
        return False
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in ("y", "yes", "1", "true", "x")


# ---------------------------------------------------------------------------
# Policyholder name parsing
# ---------------------------------------------------------------------------

_DBA_RE = re.compile(r"\bDBA\s*:\s*", re.IGNORECASE)

def parse_policyholder_name(raw: str) -> tuple[str, Optional[str]]:
    """
    Split SmartPay insured name into (legal_name, dba_name).

    Examples
    --------
    "Kihei Auto Sales Inc DBA: Maui Express Lube, ..."
        → ("Kihei Auto Sales Inc", "Maui Express Lube, ...")
    "Valerios Painting Inc. (a Corp...)"
        → ("Valerios Painting Inc. (a Corp...)", None)
    """
    match = _DBA_RE.search(raw)
    if match:
        legal = raw[: match.start()].strip()
        dba   = raw[match.end() :].strip() or None
        return legal, dba
    return raw.strip(), None


# ---------------------------------------------------------------------------
# Per-row error record
# ---------------------------------------------------------------------------

@dataclass
class ParseError:
    row: int
    error: str
    raw: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {"row": self.row, "error": self.error, "raw": self.raw}


# ---------------------------------------------------------------------------
# DB helpers: policyholders
# ---------------------------------------------------------------------------

async def upsert_policyholder(
    conn: asyncpg.Connection,
    raw_name: str,
    dba_name: Optional[str] = None,
) -> int:
    """
    Get or create a policyholder row by legal_name.

    If *raw_name* contains 'DBA:' it is split automatically unless *dba_name*
    is supplied explicitly.  Returns policyholder_id.
    """
    legal_name, parsed_dba = parse_policyholder_name(raw_name)
    dba = dba_name if dba_name is not None else parsed_dba

    # Try to find existing by legal_name (case-insensitive exact match)
    existing = await conn.fetchval(
        """
        SELECT policyholder_id
        FROM   auditai.policyholders
        WHERE  lower(legal_name) = lower($1)
          AND  deleted_at IS NULL
        LIMIT  1
        """,
        legal_name,
    )
    if existing:
        return existing

    # Insert new row; if a concurrent insert races us, fetch the winner
    try:
        ph_id = await conn.fetchval(
            """
            INSERT INTO auditai.policyholders (legal_name, dba_name)
            VALUES ($1, $2)
            RETURNING policyholder_id
            """,
            legal_name,
            dba,
        )
        return ph_id
    except asyncpg.UniqueViolationError:
        # Race condition — another process inserted between our SELECT and INSERT
        return await conn.fetchval(
            """
            SELECT policyholder_id FROM auditai.policyholders
            WHERE lower(legal_name) = lower($1) AND deleted_at IS NULL
            LIMIT 1
            """,
            legal_name,
        )


# ---------------------------------------------------------------------------
# DB helpers: policies
# ---------------------------------------------------------------------------

_VALID_STATUSES = {"Active", "Inactive", "Cancelled", "Pending Cancellation"}


def _normalise_status(raw: Any) -> str:
    """Map raw SmartPay policy_status cell to a DB-valid value."""
    if raw is None:
        return "Active"
    s = str(raw).strip()
    # Exact match
    if s in _VALID_STATUSES:
        return s
    # Case-insensitive
    sl = s.lower()
    for v in _VALID_STATUSES:
        if sl == v.lower():
            return v
    # Partial/fuzzy
    if "cancel" in sl:
        return "Cancelled"
    if "pend" in sl:
        return "Pending Cancellation"
    if "inact" in sl:
        return "Inactive"
    return "Active"


async def lookup_policy(
    conn: asyncpg.Connection,
    policy_number: str,
    carrier_id: int,
) -> Optional[int]:
    """Return policy_id for (policy_number, carrier_id) or None if unknown."""
    return await conn.fetchval(
        """
        SELECT policy_id
        FROM   auditai.policies
        WHERE  policy_number = $1
          AND  carrier_id    = $2
          AND  deleted_at    IS NULL
        LIMIT  1
        """,
        policy_number.strip(),
        carrier_id,
    )


async def lookup_or_create_policy(
    conn: asyncpg.Connection,
    policy_number: str,
    carrier_id: int,
    *,
    policyholder_name: Optional[str] = None,
    effective_date:    Optional[date] = None,
    expiration_date:   Optional[date] = None,
    cancellation_date: Optional[date] = None,
    policy_status:     Optional[str]  = None,
    premium_written:   Optional[Decimal] = None,
    primary_state:     Optional[str]  = None,
    multi_state:       bool = False,
) -> int:
    """
    Return the policy_id for *policy_number* / *carrier_id*, creating the
    policy (and policyholder) row on-the-fly when it does not yet exist.

    This allows the first file upload to seed the ``policies`` table so that
    subsequent uploads for the same policy succeed without manual DB prep.

    Parameters
    ----------
    policy_number, carrier_id
        Natural + FK key — always required.
    policyholder_name
        Raw SmartPay insured name (may contain "DBA:" suffix).  Defaults to
        the policy_number string when absent.
    effective_date
        Policy start date.  Defaults to today when absent.
    expiration_date
        Policy end date.  Must be > effective_date (DB CHECK constraint).
        Defaults to effective_date + 1 year when absent.
    cancellation_date
        Optional; NULL is acceptable.
    policy_status
        One of "Active", "Inactive", "Cancelled", "Pending Cancellation".
        Fuzzy-mapped; defaults to "Active".
    premium_written
        Full-term premium.  Defaults to 0 when absent (e.g. payroll-only files).
    primary_state
        Two-char state code.  NULL is allowed during ingestion (schema comment:
        "allow NULL during ingestion before enrichment").  Populated by the
        payroll_var_class parser when it detects a single-state policy.
    multi_state
        Set True when the payroll_var_class parser finds multiple states for
        this policy; clears primary_state per the DB CHECK constraint.
    """
    # ── Fast path: policy already exists ──────────────────────────────────
    pid = await lookup_policy(conn, policy_number, carrier_id)
    if pid is not None:
        return pid

    # ── Resolve / default field values ────────────────────────────────────
    eff = effective_date or date.today()
    # expiration must be strictly after effective (DB CHECK)
    if expiration_date and expiration_date > eff:
        exp = expiration_date
    else:
        exp = date(eff.year + 1, eff.month, eff.day)

    status  = _normalise_status(policy_status)
    premium = premium_written if premium_written is not None else Decimal("0")
    ph_name = (policyholder_name or "").strip() or policy_number

    # Enforce DB CHECK: multi_state TRUE → primary_state must be NULL
    if multi_state:
        primary_state = None
    elif primary_state:
        primary_state = primary_state.strip().upper()[:2]

    # ── Upsert policyholder ────────────────────────────────────────────────
    policyholder_id = await upsert_policyholder(conn, ph_name)

    # ── Insert policy — ON CONFLICT handles a race between two parsers ─────
    try:
        new_pid = await conn.fetchval(
            """
            INSERT INTO auditai.policies
                (policy_number, carrier_id, policyholder_id,
                 effective_date, expiration_date, cancellation_date,
                 policy_status, premium_written, primary_state, multi_state)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
            ON CONFLICT (policy_number) DO UPDATE
                SET carrier_id   = EXCLUDED.carrier_id,
                    updated_at   = now()
            RETURNING policy_id
            """,
            policy_number.strip(),
            carrier_id,
            policyholder_id,
            eff,
            exp,
            cancellation_date,
            status,
            premium,
            primary_state,
            multi_state,
        )
        logger.info(
            "[base] Auto-created policy '%s' (carrier=%d, policy_id=%d)",
            policy_number, carrier_id, new_pid,
        )
        return new_pid
    except Exception as exc:
        # Absolute fallback — fetch whatever row won the race
        logger.warning(
            "[base] lookup_or_create_policy race for '%s': %s — re-fetching",
            policy_number, exc,
        )
        pid = await lookup_policy(conn, policy_number, carrier_id)
        if pid:
            return pid
        raise


async def update_policy_state(
    conn: asyncpg.Connection,
    policy_id: int,
    states: set[str],
) -> None:
    """
    Enrich a policy's state fields after parsing payroll_var_class rows.

    Called once per policy at the end of the payroll_var_class parser with
    the full set of distinct state codes seen for that policy.

    Logic
    -----
    - 1 distinct state  → single-state policy: set primary_state = that code,
                          multi_state = FALSE
    - 2+ distinct states → multi-state policy: set primary_state = NULL,
                           multi_state = TRUE  (DB CHECK requires this pairing)
    - 0 states           → no-op (nothing to set)
    """
    if not states:
        return

    if len(states) == 1:
        primary = next(iter(states)).strip().upper()[:2]
        await conn.execute(
            """
            UPDATE auditai.policies
            SET    primary_state = $2,
                   multi_state   = FALSE,
                   updated_at    = now()
            WHERE  policy_id    = $1
              AND  (primary_state IS DISTINCT FROM $2 OR multi_state IS DISTINCT FROM FALSE)
            """,
            policy_id,
            primary,
        )
    else:
        # Multi-state: primary_state MUST be NULL (DB CHECK constraint)
        await conn.execute(
            """
            UPDATE auditai.policies
            SET    primary_state = NULL,
                   multi_state   = TRUE,
                   updated_at    = now()
            WHERE  policy_id    = $1
              AND  (multi_state IS DISTINCT FROM TRUE)
            """,
            policy_id,
        )


# ---------------------------------------------------------------------------
# DB helpers: class codes
# ---------------------------------------------------------------------------

async def upsert_class_code(
    conn: asyncpg.Connection,
    code: str,
    description: Optional[str] = None,
) -> int:
    """
    INSERT … ON CONFLICT DO UPDATE for auditai.class_codes.
    Returns class_code_id.
    """
    return await conn.fetchval(
        """
        INSERT INTO auditai.class_codes (code, description)
        VALUES ($1, $2)
        ON CONFLICT (code) DO UPDATE
            SET description = COALESCE(EXCLUDED.description, auditai.class_codes.description),
                updated_at  = now()
        RETURNING class_code_id
        """,
        code.strip(),
        description.strip() if description else None,
    )


# ---------------------------------------------------------------------------
# DB helpers: agencies
# ---------------------------------------------------------------------------

async def lookup_or_create_agency(
    conn: asyncpg.Connection,
    agency_name: str,
) -> Optional[int]:
    """
    Look up agency_id by name.  If not found, insert a new row.
    Returns None when agency_name is blank.
    """
    name = agency_name.strip() if agency_name else ""
    if not name:
        return None
    row = await conn.fetchrow(
        """
        SELECT agency_id FROM auditai.agencies
        WHERE  agency_name = $1 AND deleted_at IS NULL
        LIMIT 1
        """,
        name,
    )
    if row:
        return row["agency_id"]
    return await conn.fetchval(
        "INSERT INTO auditai.agencies (agency_name) VALUES ($1) RETURNING agency_id",
        name,
    )
