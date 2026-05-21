"""
AuditAI · Policies Router
===========================
Covers the All Policies list page and every tab on the Policy Detail page.

Endpoints
---------
GET  /policies                               → Filtered, paginated policy list
GET  /policies/{policy_id}                   → Policy detail header
GET  /policies/by-number/{policy_number}     → Lookup policy_id by natural key
GET  /policies/{policy_id}/premium-variance  → Tab 1: Premium Variance
GET  /policies/{policy_id}/payroll-variance  → Tab 2: Payroll Variance (policy level)
GET  /policies/{policy_id}/class-code-variance → Tab 3: Class Code Variance
GET  /policies/{policy_id}/payroll-reports   → Tab 4: Payroll Reports
GET  /policies/{policy_id}/analysis         → Tab 5: AI Analysis narrative
"""

from typing import Optional
from fastapi import APIRouter, HTTPException, Query
import asyncpg

from app.dependencies import ConnDep, PageDep
from app.schemas.policies import (
    PolicyListRow, PolicyListResponse,
    PolicyDetailHeader,
    PremiumVarianceTab,
    PayrollVariancePolicyTab,
    ClassCodeVarianceTab, ClassCodeVarianceRow,
    PayrollReportsTab, PayrollSubmissionSummary, ZeroPayrollRow, MissingPayrollRow,
    AIAnalysisTab,
)

router = APIRouter(prefix="/policies", tags=["Policies"])


# ---------------------------------------------------------------------------
# Internal helper — policy existence guard
# ---------------------------------------------------------------------------

async def _get_policy_or_404(conn: asyncpg.Connection, policy_id: int) -> asyncpg.Record:
    row = await conn.fetchrow(
        """
        SELECT p.*
        FROM auditai.v_policies p
        WHERE p.policy_id = $1
        """,
        policy_id,
    )
    if row is None:
        raise HTTPException(status_code=404, detail=f"Policy {policy_id} not found.")
    return row


# ===========================================================================
# ALL POLICIES LIST
# ===========================================================================

@router.get(
    "",
    response_model=PolicyListResponse,
    summary="Paginated, filtered policy list",
)
async def list_policies(
    conn:        ConnDep,
    pagination:  PageDep,
    carrier_id:  Optional[int] = Query(None),
    status:      Optional[str] = Query(None, description="Active|Inactive|Cancelled|Pending Cancellation"),
    risk:        Optional[str] = Query(None, description="High|Medium|Low"),
    state:       Optional[str] = Query(None, max_length=5, description="Two-letter state code or 'Multi'"),
    q:           Optional[str] = Query(None, description="Search policy # or policyholder name"),
    sort_by:     str           = Query("policy_number", description="Column to sort by"),
    sort_order:  str           = Query("asc",           description="asc or desc"),
):
    """
    Returns the All Policies table with all filter, search, and sort options
    that the wireframe exposes. Joins the latest premium variance snapshot
    to provide variance columns on each row.

    Filtering:
    - carrier_id: scope to one carrier
    - status: policy_status (Active / Inactive / Cancelled / Pending Cancellation)
    - risk: risk_level (High / Medium / Low)
    - state: primary_state or 'Multi' for multi_state = true
    - q: ILIKE search on policy_number, legal_name, dba_name
    """

    # ── Validate sort inputs to prevent SQL injection ──────────────────────
    SORTABLE = {
        "policy_number", "legal_name", "primary_state",
        "effective_date", "policy_status", "premium_written",
        "actual_premium", "est_premium_end", "variance_amount", "variance_pct",
        "risk_level",
    }
    if sort_by not in SORTABLE:
        sort_by = "policy_number"
    if sort_order.lower() not in ("asc", "desc"):
        sort_order = "asc"

    # ── Build dynamic WHERE clauses ────────────────────────────────────────
    conditions: list[str] = []
    params:     list      = []
    idx = 1

    if carrier_id is not None:
        conditions.append(f"p.carrier_id = ${idx}")
        params.append(carrier_id); idx += 1

    if status:
        conditions.append(f"p.policy_status = ${idx}")
        params.append(status); idx += 1

    if risk:
        conditions.append(f"p.risk_level = ${idx}")
        params.append(risk); idx += 1

    if state:
        if state.upper() == "MULTI":
            conditions.append("p.multi_state = TRUE")
        else:
            conditions.append(f"p.primary_state = ${idx}")
            params.append(state.upper()); idx += 1

    if q:
        conditions.append(
            f"(p.policy_number ILIKE ${idx} OR p.policyholder_name ILIKE ${idx} OR p.policyholder_dba ILIKE ${idx})"
        )
        params.append(f"%{q}%"); idx += 1

    where_sql = ("WHERE " + " AND ".join(conditions)) if conditions else ""

    # ── Map sort_by → actual SQL column reference ──────────────────────────
    sort_col_map = {
        "policy_number":  "p.policy_number",
        "legal_name":     "p.policyholder_name",
        "primary_state":  "COALESCE(p.primary_state, 'Multi')",
        "effective_date": "p.effective_date",
        "policy_status":  "p.policy_status",
        "premium_written":"p.premium_written",
        "actual_premium": "pv.actual_premium",
        "est_premium_end":"pv.est_premium_end",
        "variance_amount":"pv.variance_amount",
        "variance_pct":   "pv.variance_pct",
        "risk_level":     "p.risk_level",
    }
    order_sql = f"{sort_col_map[sort_by]} {sort_order.upper()} NULLS LAST"

    base_query = f"""
        FROM auditai.v_policies p
        LEFT JOIN auditai.v_premium_variance_latest pv
            ON pv.policy_id = p.policy_id
        {where_sql}
    """

    # ── Total count ────────────────────────────────────────────────────────
    total = await conn.fetchval(f"SELECT COUNT(*) {base_query}", *params)

    # ── Paginated results ──────────────────────────────────────────────────
    params_page = params + [pagination.limit, pagination.offset]
    rows = await conn.fetch(
        f"""
        SELECT
            p.policy_id,
            p.policy_number,
            p.policyholder_name  AS legal_name,
            p.policyholder_dba   AS dba_name,
            CASE WHEN p.multi_state THEN 'Multi' ELSE p.primary_state END AS primary_state,
            p.multi_state,
            p.effective_date,
            p.expiration_date,
            p.policy_status,
            p.premium_written,
            pv.actual_premium,
            pv.est_premium_end,
            pv.variance_amount,
            pv.variance_pct,
            p.risk_level,
            p.carrier_name,
            p.agency_name
        {base_query}
        ORDER BY {order_sql}
        LIMIT ${idx} OFFSET ${idx+1}
        """,
        *params_page,
    )

    items = [PolicyListRow(**dict(r)) for r in rows]

    return PolicyListResponse(
        total=total,
        limit=pagination.limit,
        offset=pagination.offset,
        items=items,
    )


# ===========================================================================
# LOOKUP BY NATURAL KEY
# ===========================================================================

@router.get(
    "/by-number/{policy_number}",
    response_model=PolicyDetailHeader,
    summary="Look up a policy by its natural key (policy_number)",
)
async def get_policy_by_number(
    policy_number: str,
    conn: ConnDep,
):
    """
    Allows the frontend search bar to resolve a policy_number string to
    a full detail header.  Redirecting to /policies/{policy_id} is the
    preferred pattern once the ID is known.
    """
    row = await conn.fetchrow(
        """
        SELECT p.policy_id
        FROM auditai.v_policies p
        WHERE p.policy_number = $1
        """,
        policy_number.upper(),
    )
    if row is None:
        raise HTTPException(status_code=404, detail=f"Policy number '{policy_number}' not found.")

    return await get_policy_detail(row["policy_id"], conn)


# ===========================================================================
# POLICY DETAIL HEADER
# ===========================================================================

@router.get(
    "/{policy_id}",
    response_model=PolicyDetailHeader,
    summary="Policy detail header (above tab strip)",
)
async def get_policy_detail(
    policy_id: int,
    conn: ConnDep,
):
    """
    Returns the policy header rendered above the tab strip in the wireframe:
    insured name, policy number, status badge, and the 8-column meta grid
    (Effective, Expiration, Cancellation, Carrier, State, Premium as Written,
    Total Estimated Payroll, Risk).
    """
    p = await _get_policy_or_404(conn, policy_id)

    # Latest estimated payroll from payroll_variance_policy
    est_payroll = await conn.fetchval(
        """
        SELECT pvp.est_payroll
        FROM auditai.v_payroll_variance_policy_latest pvp
        WHERE pvp.policy_id = $1
        """,
        policy_id,
    )

    # v_policies already exposes policyholder_name / policyholder_dba via JOIN;
    # policyholder_id is not projected by the view, so no separate lookup needed.
    return PolicyDetailHeader(
        policy_id=p["policy_id"],
        policy_number=p["policy_number"],
        legal_name=p["policyholder_name"],
        dba_name=p["policyholder_dba"],
        policy_status=p["policy_status"],
        effective_date=p["effective_date"],
        expiration_date=p["expiration_date"],
        cancellation_date=p["cancellation_date"],
        primary_state=p["primary_state"] if not p["multi_state"] else None,
        multi_state=p["multi_state"],
        carrier_name=p["carrier_name"],
        agency_name=p["agency_name"],
        premium_written=p["premium_written"],
        risk_level=p["risk_level"],
        sprs_enabled=p["sprs_enabled"],
        payment_frequency=p["payment_frequency"],
        est_payroll_total=est_payroll,
    )


# ===========================================================================
# TAB 1 — PREMIUM VARIANCE
# ===========================================================================

@router.get(
    "/{policy_id}/premium-variance",
    response_model=PremiumVarianceTab,
    summary="Tab 1 · Premium Variance",
)
async def get_premium_variance(
    policy_id: int,
    conn: ConnDep,
):
    """
    Returns the latest premium variance snapshot for this policy:
    Actual Premium to Date, Est. Premium to End Date, Variance $, Variance %.

    Uses the v_premium_variance_latest view which selects the most recent
    complete ingestion run for each policy.
    """
    await _get_policy_or_404(conn, policy_id)

    row = await conn.fetchrow(
        """
        SELECT
            pv.policy_id,
            pv.as_of_date,
            pv.actual_premium,
            pv.est_premium_end,
            pv.variance_amount,
            pv.variance_pct,
            pv.ingestion_run_id,
            ir.run_at AS ingestion_run_at
        FROM auditai.v_premium_variance_latest pv
        JOIN auditai.ingestion_runs ir ON ir.run_id = pv.ingestion_run_id
        WHERE pv.policy_id = $1
        """,
        policy_id,
    )

    if row is None:
        # No data ingested yet — return empty tab with None values
        return PremiumVarianceTab(
            policy_id=policy_id,
            as_of_date=None, actual_premium=None,
            est_premium_end=None, variance_amount=None,
            variance_pct=None, ingestion_run_id=None, ingestion_run_at=None,
        )

    return PremiumVarianceTab(**dict(row))


# ===========================================================================
# TAB 2 — PAYROLL VARIANCE (policy level)
# ===========================================================================

@router.get(
    "/{policy_id}/payroll-variance",
    response_model=PayrollVariancePolicyTab,
    summary="Tab 2 · Payroll Variance (policy-level summary)",
)
async def get_payroll_variance_policy(
    policy_id: int,
    conn: ConnDep,
):
    """
    Returns the seven payroll variance metrics displayed in the Payroll Variance tab:
    Est. Payroll, Actual As Reported, Reported Over/Under, Reported %,
    Actual As Classified, Classified Over/Under, Classified %.

    Sourced from v_payroll_variance_policy_latest.
    """
    await _get_policy_or_404(conn, policy_id)

    row = await conn.fetchrow(
        """
        SELECT
            pvp.policy_id,
            pvp.as_of_date,
            pvp.est_payroll,
            pvp.actual_payroll_reported,
            pvp.reported_over_under,
            pvp.reported_pct,
            pvp.actual_payroll_classified,
            pvp.classified_over_under,
            pvp.classified_pct,
            pvp.ingestion_run_id,
            ir.run_at AS ingestion_run_at
        FROM auditai.v_payroll_variance_policy_latest pvp
        JOIN auditai.ingestion_runs ir ON ir.run_id = pvp.ingestion_run_id
        WHERE pvp.policy_id = $1
        """,
        policy_id,
    )

    if row is None:
        return PayrollVariancePolicyTab(
            policy_id=policy_id,
            as_of_date=None, est_payroll=None, actual_payroll_reported=None,
            reported_over_under=None, reported_pct=None,
            actual_payroll_classified=None, classified_over_under=None,
            classified_pct=None, ingestion_run_id=None, ingestion_run_at=None,
        )

    return PayrollVariancePolicyTab(**dict(row))


# ===========================================================================
# TAB 3 — CLASS CODE VARIANCE
# ===========================================================================

@router.get(
    "/{policy_id}/class-code-variance",
    response_model=ClassCodeVarianceTab,
    summary="Tab 3 · Class Code Variance breakdown",
)
async def get_class_code_variance(
    policy_id:  int,
    conn:       ConnDep,
    state_code: Optional[str] = Query(None, max_length=2, description="Filter to one state"),
):
    """
    Returns the class-code-level payroll variance table for the policy,
    optionally filtered to a specific state.

    Each row includes: State, Class Code, Class Description,
    Est. Payroll (YTD), Actual As Reported, Reported Over/Under, Reported %,
    Actual As Classified, Classified Over/Under, Classified %.

    Sourced from payroll_variance_class using the most recent complete ingestion run.
    """
    await _get_policy_or_404(conn, policy_id)

    # Find the most recent complete ingestion_run_id for this policy's class-code data
    latest_run_id = await conn.fetchval(
        """
        SELECT pvc.ingestion_run_id
        FROM auditai.payroll_variance_class pvc
        JOIN auditai.ingestion_runs ir ON ir.run_id = pvc.ingestion_run_id
        WHERE pvc.policy_id = $1
          AND ir.status = 'complete'
        ORDER BY ir.run_at DESC
        LIMIT 1
        """,
        policy_id,
    )

    as_of_date = None
    rows_raw   = []

    if latest_run_id:
        state_clause = ""
        params: list = [policy_id, latest_run_id]
        if state_code:
            state_clause = "AND pvc.state_code = $3"
            params.append(state_code.upper())

        rows_raw = await conn.fetch(
            f"""
            SELECT
                pvc.pvc_id,
                pvc.state_code,
                cc.code                     AS class_code,
                cc.description              AS class_description,
                pvc.est_payroll,
                pvc.actual_reported,
                pvc.reported_over_under,
                pvc.reported_pct,
                pvc.actual_classified,
                pvc.classified_over_under,
                pvc.classified_pct,
                pvc.as_of_date
            FROM auditai.payroll_variance_class pvc
            JOIN auditai.class_codes cc ON cc.class_code_id = pvc.class_code_id
            WHERE pvc.policy_id = $1
              AND pvc.ingestion_run_id = $2
              {state_clause}
            ORDER BY pvc.state_code, cc.code
            """,
            *params,
        )

        if rows_raw:
            as_of_date = rows_raw[0]["as_of_date"]

    rows = [
        ClassCodeVarianceRow(
            pvc_id=r["pvc_id"],
            state_code=r["state_code"],
            class_code=r["class_code"],
            class_description=r["class_description"],
            est_payroll=r["est_payroll"],
            actual_reported=r["actual_reported"],
            reported_over_under=r["reported_over_under"],
            reported_pct=r["reported_pct"],
            actual_classified=r["actual_classified"],
            classified_over_under=r["classified_over_under"],
            classified_pct=r["classified_pct"],
        )
        for r in rows_raw
    ]

    return ClassCodeVarianceTab(
        policy_id=policy_id,
        as_of_date=as_of_date,
        rows=rows,
        ingestion_run_id=latest_run_id,
    )


# ===========================================================================
# TAB 4 — PAYROLL REPORTS  (submission summary + zero + missing)
# ===========================================================================

@router.get(
    "/{policy_id}/payroll-reports",
    response_model=PayrollReportsTab,
    summary="Tab 4 · Payroll Reports (submission summary, zero payroll, missing payroll)",
)
async def get_payroll_reports(
    policy_id: int,
    conn: ConnDep,
):
    """
    Returns three sections for the Payroll Reports tab:

    1. Submission summary card block:
       - Payrolls Expected (from policies.payrolls_expected)
       - Payrolls Received (count of distinct zero_payroll + payroll report rows)
       - Missing Payrolls  (count of unresolved missing_payroll rows)
       - Submission Rate   (received / expected × 100)

    2. Zero Payroll Submissions table — all zero_payroll rows for this policy
       ordered by report_date DESC.

    3. Late / Missing Payroll Reports table — all missing_payroll rows
       (unresolved first) ordered by check_date DESC.
    """
    policy_row = await _get_policy_or_404(conn, policy_id)

    # ── Submission summary ─────────────────────────────────────────────────
    payrolls_expected = policy_row["payrolls_expected"]

    # Received = count of zero_payroll rows (each represents a period reported)
    zero_count = await conn.fetchval(
        "SELECT COUNT(*) FROM auditai.zero_payroll WHERE policy_id = $1",
        policy_id,
    ) or 0

    # Missing = unresolved missing_payroll rows
    missing_count = await conn.fetchval(
        """
        SELECT COUNT(*)
        FROM auditai.missing_payroll
        WHERE policy_id = $1 AND resolved_at IS NULL
        """,
        policy_id,
    ) or 0

    # Received = expected - missing (or zero_count if expected not set)
    if payrolls_expected and payrolls_expected > 0:
        received = payrolls_expected - missing_count
        rate = round((received / payrolls_expected) * 100, 1)
    else:
        received = zero_count
        rate = None

    summary = PayrollSubmissionSummary(
        payrolls_expected=payrolls_expected,
        payrolls_received=max(received, 0),
        missing_count=missing_count,
        submission_rate=rate,
    )

    # ── Zero payroll rows ──────────────────────────────────────────────────
    zp_rows = await conn.fetch(
        """
        SELECT
            zp.zp_id,
            zp.report_date,
            zp.zero_reason,
            zp.other_reason,
            zp.payroll_vendor,
            zp.sprs_enabled,
            a.agency_name
        FROM auditai.zero_payroll zp
        LEFT JOIN auditai.agencies a ON a.agency_id = zp.agency_id
        WHERE zp.policy_id = $1
        ORDER BY zp.report_date DESC
        """,
        policy_id,
    )

    zero_payrolls = [
        ZeroPayrollRow(
            zp_id=r["zp_id"],
            report_date=r["report_date"],
            zero_reason=r["zero_reason"],
            other_reason=r["other_reason"],
            payroll_vendor=r["payroll_vendor"],
            sprs_enabled=r["sprs_enabled"],
            agency_name=r["agency_name"],
        )
        for r in zp_rows
    ]

    # ── Missing payroll rows ───────────────────────────────────────────────
    mp_rows = await conn.fetch(
        """
        SELECT
            mp.mp_id,
            mp.check_date,
            mp.days_since_due,
            mp.notice_instance,
            mp.payroll_vendor,
            mp.sprs_enabled,
            mp.payment_cycle,
            mp.resolved_at
        FROM auditai.missing_payroll mp
        WHERE mp.policy_id = $1
        ORDER BY mp.resolved_at NULLS FIRST, mp.check_date DESC
        """,
        policy_id,
    )

    missing_payrolls = [
        MissingPayrollRow(
            mp_id=r["mp_id"],
            check_date=r["check_date"],
            days_since_due=r["days_since_due"],
            notice_instance=r["notice_instance"],
            payroll_vendor=r["payroll_vendor"],
            sprs_enabled=r["sprs_enabled"],
            payment_cycle=r["payment_cycle"],
            resolved_at=r["resolved_at"],
        )
        for r in mp_rows
    ]

    return PayrollReportsTab(
        policy_id=policy_id,
        summary=summary,
        zero_payrolls=zero_payrolls,
        missing_payrolls=missing_payrolls,
    )


# ===========================================================================
# TAB 5 — AI ANALYSIS
# ===========================================================================

@router.get(
    "/{policy_id}/analysis",
    response_model=AIAnalysisTab,
    summary="Tab 5 · AI Analysis narrative",
)
async def get_ai_analysis(
    policy_id: int,
    conn: ConnDep,
):
    """
    Returns the AI-generated audit narrative for this policy.

    The narrative is stored in the **policy_analysis** table (generated async
    by the stream:ai_analysis worker and cached in Redis at policy:{id}:analysis).

    Status values:
    - "ready"         — narrative available
    - "generating"    — job queued / in progress
    - "not_available" — never requested or generation failed
    """
    policy_row = await _get_policy_or_404(conn, policy_id)

    row = await conn.fetchrow(
        """
        SELECT narrative, generated_at, status
        FROM auditai.policy_analysis
        WHERE policy_id = $1
        ORDER BY generated_at DESC
        LIMIT 1
        """,
        policy_id,
    )

    if row is None:
        return AIAnalysisTab(
            policy_id=policy_id,
            policy_number=policy_row["policy_number"],
            narrative=None,
            generated_at=None,
            status="not_available",
        )

    return AIAnalysisTab(
        policy_id=policy_id,
        policy_number=policy_row["policy_number"],
        narrative=row["narrative"],
        generated_at=row["generated_at"],
        status=row["status"],
    )