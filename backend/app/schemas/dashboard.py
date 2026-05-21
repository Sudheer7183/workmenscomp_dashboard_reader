"""
AuditAI · Dashboard Schemas
==============================
Response models for all dashboard-level aggregations.
Maps directly to the wireframe's KPI cards, donut charts, bar chart,
and variance-threshold summary cards.
"""

from decimal import Decimal
from typing import Optional
from app.schemas import APIModel


# ---------------------------------------------------------------------------
# KPI cards  (top 4 cards in the wireframe)
# ---------------------------------------------------------------------------

class DashboardKPIs(APIModel):
    """
    Aggregated KPI values for one carrier's policy book.
    Sourced from v_dashboard_summary view.
    """
    carrier_id:           int
    total_policies:       int
    active_count:         int
    high_risk_count:      int
    medium_risk_count:    int
    low_risk_count:       int
    total_premium_written: Optional[Decimal]  # "Total Policy Book Premium"
    total_actual_premium:  Optional[Decimal]  # "Actual Premium to Date"
    total_est_premium_end: Optional[Decimal]  # "Est. Premium to End Date"
    total_variance_amount: Optional[Decimal]  # Sum of all variance_amount


# ---------------------------------------------------------------------------
# Status distribution donut  (Policy Status chart)
# ---------------------------------------------------------------------------

class StatusBucket(APIModel):
    status: str
    count:  int


class StatusDistribution(APIModel):
    buckets: list[StatusBucket]


# ---------------------------------------------------------------------------
# Risk distribution donut  (Policy Risk Distribution chart)
# ---------------------------------------------------------------------------

class RiskBucket(APIModel):
    risk_level: str
    count:      int


class RiskDistribution(APIModel):
    buckets: list[RiskBucket]


# ---------------------------------------------------------------------------
# State bar chart  (Policies by State & Risk Profile)
# ---------------------------------------------------------------------------

class StateRiskRow(APIModel):
    state_code:   str
    high_count:   int
    medium_count: int
    low_count:    int
    total_count:  int


class StateRiskChart(APIModel):
    rows: list[StateRiskRow]


# ---------------------------------------------------------------------------
# Variance threshold summary cards
# (# Policies Over / Under 30% threshold)
# ---------------------------------------------------------------------------

class VarianceThresholdSummary(APIModel):
    threshold_pct:          float         # e.g. 0.30 for 30%
    over_threshold_count:   int
    over_threshold_amount:  Optional[Decimal]   # sum of variance_amount for over-threshold
    under_threshold_count:  int
    under_threshold_amount: Optional[Decimal]   # sum of variance_amount for under-threshold


# ---------------------------------------------------------------------------
# Global search result (policy number autocomplete / search bar)
# ---------------------------------------------------------------------------

class SearchHit(APIModel):
    policy_id:     int
    policy_number: str
    legal_name:    str
    dba_name:      Optional[str]
    policy_status: str
    risk_level:    Optional[str]


class SearchResults(APIModel):
    query:   str
    results: list[SearchHit]
