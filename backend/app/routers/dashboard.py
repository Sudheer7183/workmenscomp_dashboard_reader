"""
AuditAI · Dashboard Router
============================
All endpoints consumed by the Dashboard page in the wireframe.

Endpoints
---------
GET  /dashboard/kpis              → Four KPI cards
GET  /dashboard/status-distribution → Policy status donut chart
GET  /dashboard/risk-distribution   → Risk profile donut chart
GET  /dashboard/state-chart         → Policies by state × risk bar chart
GET  /dashboard/variance-threshold  → Over/Under 30% variance summary cards
GET  /dashboard/search              → Global policy search bar
"""

from typing import Optional
from fastapi import APIRouter, HTTPException, Query
import asyncpg

from app.dependencies import ConnDep
from app.schemas.dashboard import (
    DashboardKPIs,
    StatusDistribution, StatusBucket,
    RiskDistribution, RiskBucket,
    StateRiskChart, StateRiskRow,
    VarianceThresholdSummary,
    SearchResults, SearchHit,
)

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


# ---------------------------------------------------------------------------
# Helper — carrier existence guard
# ---------------------------------------------------------------------------

async def _require_carrier(conn: asyncpg.Connection, carrier_id: int) -> None:
    exists = await conn.fetchval(
        "SELECT 1 FROM auditai.carriers WHERE carrier_id = $1 AND deleted_at IS NULL",
        carrier_id,
    )
    if not exists:
        raise HTTPException(status_code=404, detail=f"Carrier {carrier_id} not found.")


# ---------------------------------------------------------------------------
# GET /dashboard/kpis
# ---------------------------------------------------------------------------

@router.get("/kpis", response_model=DashboardKPIs, summary="Dashboard KPI cards")
async def get_dashboard_kpis(
    conn: ConnDep,
    carrier_id: int = Query(..., description="Carrier to scope the KPIs to"),
):
    """
    Returns the four KPI cards:
    - Total Policy Book Premium (policy.premium_written sum)
    - Actual Premium to Date   (latest premium_variance.actual_premium sum)
    - Estimated Premium to End Date
    - Total Variance Amount
    Plus risk and status counts used by the donut charts.

    Sourced from the **v_dashboard_summary** materialized view.
    """
    await _require_carrier(conn, carrier_id)

    row = await conn.fetchrow(
        """
        SELECT *
        FROM auditai.v_dashboard_summary
        WHERE carrier_id = $1
        """,
        carrier_id,
    )

    if row is None:
        # Carrier exists but has no policies yet — return zeroed-out object
        return DashboardKPIs(
            carrier_id=carrier_id,
            total_policies=0, active_count=0,
            high_risk_count=0, medium_risk_count=0, low_risk_count=0,
            total_premium_written=None, total_actual_premium=None,
            total_est_premium_end=None, total_variance_amount=None,
        )

    return DashboardKPIs(
        carrier_id=carrier_id,
        total_policies=row["total_policies"] or 0,
        active_count=row["active_count"] or 0,
        high_risk_count=row["high_risk_count"] or 0,
        medium_risk_count=row["medium_risk_count"] or 0,
        low_risk_count=row["low_risk_count"] or 0,
        total_premium_written=row["total_premium_written"],
        total_actual_premium=row["total_actual_premium"],
        total_est_premium_end=row["total_est_premium_end"],
        total_variance_amount=row["total_variance_amount"],
    )


# ---------------------------------------------------------------------------
# GET /dashboard/status-distribution
# ---------------------------------------------------------------------------

@router.get(
    "/status-distribution",
    response_model=StatusDistribution,
    summary="Policy status donut chart data",
)
async def get_status_distribution(
    conn: ConnDep,
    carrier_id: int = Query(...),
):
    """
    Returns count of policies per status for the Policy Status donut chart.
    Only non-deleted policies are counted.
    """
    await _require_carrier(conn, carrier_id)

    rows = await conn.fetch(
        """
        SELECT policy_status AS status, COUNT(*) AS count
        FROM auditai.v_policies
        WHERE carrier_id = $1
        GROUP BY policy_status
        ORDER BY count DESC
        """,
        carrier_id,
    )
    return StatusDistribution(
        buckets=[StatusBucket(status=r["status"], count=r["count"]) for r in rows]
    )


# ---------------------------------------------------------------------------
# GET /dashboard/risk-distribution
# ---------------------------------------------------------------------------

@router.get(
    "/risk-distribution",
    response_model=RiskDistribution,
    summary="Policy risk donut chart data",
)
async def get_risk_distribution(
    conn: ConnDep,
    carrier_id: int = Query(...),
):
    """
    Returns count of policies per risk_level for the Policy Risk Distribution donut chart.
    High risk = >30% variance AND missing payrolls.
    Medium   = either condition.
    Low      = neither condition.
    (risk_level is pre-computed and stored on the policies table by the ingestion worker.)
    """
    await _require_carrier(conn, carrier_id)

    rows = await conn.fetch(
        """
        SELECT
            COALESCE(risk_level, 'Unknown') AS risk_level,
            COUNT(*)                        AS count
        FROM auditai.v_policies
        WHERE carrier_id = $1
        GROUP BY risk_level
        ORDER BY
            CASE risk_level
                WHEN 'High'   THEN 1
                WHEN 'Medium' THEN 2
                WHEN 'Low'    THEN 3
                ELSE 4
            END
        """,
        carrier_id,
    )
    return RiskDistribution(
        buckets=[RiskBucket(risk_level=r["risk_level"], count=r["count"]) for r in rows]
    )


# ---------------------------------------------------------------------------
# GET /dashboard/state-chart
# ---------------------------------------------------------------------------

@router.get(
    "/state-chart",
    response_model=StateRiskChart,
    summary="Policies by state × risk bar chart data",
)
async def get_state_chart(
    conn: ConnDep,
    carrier_id: int  = Query(...),
    state:      Optional[str] = Query(None, max_length=2, description="Filter to single state"),
    top_n:      int  = Query(10, ge=1, le=50, description="Return top N states by policy count"),
):
    """
    Returns policy counts per state, broken out by risk level.
    Multi-state policies (primary_state IS NULL) are excluded from state breakdown.
    Optionally filtered to a single state.
    """
    await _require_carrier(conn, carrier_id)

    # primary_state IS NOT NULL guards against auto-created policies that were
    # ingested before the payroll_var_class file (which carries state info) was
    # uploaded.  multi_state = TRUE rows intentionally have primary_state = NULL
    # and are already excluded by NOT multi_state, but single-state policies
    # awaiting enrichment also have NULL and must be skipped here.
    base_filter = "carrier_id = $1 AND NOT multi_state AND primary_state IS NOT NULL"
    params: list = [carrier_id]

    if state:
        base_filter += " AND primary_state = $2"
        params.append(state.upper())
        top_n_clause = ""
    else:
        top_n_clause = f"LIMIT {top_n}"

    rows = await conn.fetch(
        f"""
        SELECT
            primary_state                                                AS state_code,
            COUNT(*) FILTER (WHERE risk_level = 'High')                  AS high_count,
            COUNT(*) FILTER (WHERE risk_level = 'Medium')                AS medium_count,
            COUNT(*) FILTER (WHERE risk_level = 'Low'
                             OR risk_level IS NULL)                       AS low_count,
            COUNT(*)                                                      AS total_count
        FROM auditai.v_policies
        WHERE {base_filter}
        GROUP BY primary_state
        ORDER BY total_count DESC
        {top_n_clause}
        """,
        *params,
    )

    return StateRiskChart(
        rows=[
            StateRiskRow(
                state_code=r["state_code"],
                high_count=r["high_count"],
                medium_count=r["medium_count"],
                low_count=r["low_count"],
                total_count=r["total_count"],
            )
            for r in rows
        ]
    )


# ---------------------------------------------------------------------------
# GET /dashboard/variance-threshold
# ---------------------------------------------------------------------------

@router.get(
    "/variance-threshold",
    response_model=VarianceThresholdSummary,
    summary="Over / under 30% variance summary cards",
)
async def get_variance_threshold(
    conn: ConnDep,
    carrier_id: int = Query(...),
):
    """
    Returns counts and total variance amounts for policies whose
    ABS(variance_pct - 1) exceeds the carrier's configured threshold
    (default 30%).

    The threshold is read from carrier_settings; defaults to 0.30 if not set.
    variance_pct is stored as a ratio (e.g. 1.17 = 117%),
    so threshold breach = ABS(variance_pct - 1) > threshold.
    """
    await _require_carrier(conn, carrier_id)

    # Fetch carrier threshold (may not exist yet → default 0.30)
    threshold = await conn.fetchval(
        """
        SELECT setting_value::NUMERIC
        FROM auditai.carrier_settings
        WHERE carrier_id = $1 AND setting_key = 'variance_threshold_pct'
        """,
        carrier_id,
    ) or 0.30

    row = await conn.fetchrow(
        """
        SELECT
            COUNT(*) FILTER (
                WHERE ABS(pv.variance_pct - 1) > $2
            )::INT                                          AS over_count,
            SUM(pv.variance_amount) FILTER (
                WHERE ABS(pv.variance_pct - 1) > $2
            )                                               AS over_amount,
            COUNT(*) FILTER (
                WHERE pv.variance_pct IS NULL
                   OR ABS(pv.variance_pct - 1) <= $2
            )::INT                                          AS under_count,
            SUM(pv.variance_amount) FILTER (
                WHERE pv.variance_pct IS NULL
                   OR ABS(pv.variance_pct - 1) <= $2
            )                                               AS under_amount
        FROM auditai.v_policies p
        LEFT JOIN auditai.v_premium_variance_latest pv USING (policy_id)
        WHERE p.carrier_id = $1
        """,
        carrier_id,
        float(threshold),
    )

    return VarianceThresholdSummary(
        threshold_pct=float(threshold),
        over_threshold_count=row["over_count"] or 0,
        over_threshold_amount=row["over_amount"],
        under_threshold_count=row["under_count"] or 0,
        under_threshold_amount=row["under_amount"],
    )


# ---------------------------------------------------------------------------
# GET /dashboard/search
# ---------------------------------------------------------------------------

@router.get(
    "/search",
    response_model=SearchResults,
    summary="Global policy search (policy # or policyholder name)",
)
async def global_search(
    conn: ConnDep,
    q:          str = Query(..., min_length=2, description="Search query"),
    carrier_id: Optional[int] = Query(None),
    limit:      int = Query(10, ge=1, le=50),
):
    """
    Full-text search over policy numbers and policyholder names.
    Uses the pg_trgm GIN index on policyholders.legal_name for fuzzy matching
    and exact prefix match on policy_number.

    Optionally scoped to a single carrier.
    """
    params: list = [f"%{q}%", limit]
    carrier_clause = ""
    if carrier_id is not None:
        carrier_clause = "AND p.carrier_id = $3"
        params.append(carrier_id)

    rows = await conn.fetch(
        f"""
        SELECT
            p.policy_id,
            p.policy_number,
            ph.legal_name,
            ph.dba_name,
            p.policy_status,
            p.risk_level
        FROM auditai.v_policies p
        JOIN auditai.policyholders ph ON ph.policyholder_id = p.policyholder_id
        WHERE (
            p.policy_number ILIKE $1
            OR ph.legal_name ILIKE $1
            OR ph.dba_name   ILIKE $1
        )
        {carrier_clause}
        ORDER BY
            -- exact prefix match first
            (p.policy_number ILIKE $1)::INT DESC,
            ph.legal_name
        LIMIT $2
        """,
        *params,
    )

    return SearchResults(
        query=q,
        results=[
            SearchHit(
                policy_id=r["policy_id"],
                policy_number=r["policy_number"],
                legal_name=r["legal_name"],
                dba_name=r["dba_name"],
                policy_status=r["policy_status"],
                risk_level=r["risk_level"],
            )
            for r in rows
        ],
    )
