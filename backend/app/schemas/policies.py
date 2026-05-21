"""
AuditAI · Policy Schemas
==========================
Request/response models covering:
  - Policy list page (with filters)
  - Policy detail header
  - Five policy-detail tabs:
      1. Premium Variance
      2. Payroll Variance (policy level)
      3. Class Code Variance (class-level breakdown)
      4. Payroll Reports (submission summary + zero payroll + missing payroll)
      5. AI Analysis
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Optional
from app.schemas import APIModel, PaginatedResponse, PaginatedResponse


# ---------------------------------------------------------------------------
# 1. Policy list row  (All Policies table)
# ---------------------------------------------------------------------------

class PolicyListRow(APIModel):
    """One row in the All Policies table. Joins policy + latest premium variance."""
    policy_id:      int
    policy_number:  str
    legal_name:     str
    dba_name:       Optional[str]
    primary_state:  Optional[str]   # "Multi" when multi_state = true
    multi_state:    bool
    effective_date: date
    expiration_date:date
    policy_status:  str
    premium_written:    Optional[Decimal]   # Policy Premium as Written
    actual_premium:     Optional[Decimal]   # from v_premium_variance_latest
    est_premium_end:    Optional[Decimal]
    variance_amount:    Optional[Decimal]
    variance_pct:       Optional[Decimal]   # stored as ratio; frontend multiplies ×100
    risk_level:         Optional[str]
    carrier_name:       str
    agency_name:        Optional[str]


class PolicyListFilters(APIModel):
    """Query parameters accepted by GET /policies."""
    carrier_id: Optional[int]   = None
    status:     Optional[str]   = None   # Active | Inactive | Cancelled | Pending Cancellation
    risk:       Optional[str]   = None   # High | Medium | Low
    state:      Optional[str]   = None   # two-letter state code or "Multi"
    q:          Optional[str]   = None   # free-text search on policy # or policyholder name


class PolicyListResponse(PaginatedResponse):
    items: list[PolicyListRow]


# ---------------------------------------------------------------------------
# 2. Policy detail header
# ---------------------------------------------------------------------------

class PolicyDetailHeader(APIModel):
    """
    Minimal policy header rendered above the tab strip.
    Matches the wireframe's ph-meta grid (Effective, Expiration, Cancellation,
    Carrier, State, Premium as Written, Est. Payroll, Risk).
    """
    policy_id:          int
    policy_number:      str
    legal_name:         str
    dba_name:           Optional[str]
    policy_status:      str
    effective_date:     date
    expiration_date:    date
    cancellation_date:  Optional[date]
    primary_state:      Optional[str]
    multi_state:        bool
    carrier_name:       str
    agency_name:        Optional[str]
    premium_written:    Optional[Decimal]
    risk_level:         Optional[str]
    sprs_enabled:       bool
    payment_frequency:  Optional[str]
    # Derived from latest payroll variance
    est_payroll_total:  Optional[Decimal]


# ---------------------------------------------------------------------------
# 3. Premium Variance tab
# ---------------------------------------------------------------------------

class PremiumVarianceTab(APIModel):
    """
    Data for the Premium Variance tab.
    Sourced from v_premium_variance_latest for the given policy_id.
    """
    policy_id:          int
    as_of_date:         Optional[date]
    actual_premium:     Optional[Decimal]   # "Actual Premium to Date"
    est_premium_end:    Optional[Decimal]   # "Estimated Premium to End Date"
    variance_amount:    Optional[Decimal]   # actual - est
    variance_pct:       Optional[Decimal]   # stored as ratio (1.17 = 117%)
    ingestion_run_id:   Optional[int]
    ingestion_run_at:   Optional[datetime]


# ---------------------------------------------------------------------------
# 4. Payroll Variance tab  (policy level)
# ---------------------------------------------------------------------------

class PayrollVariancePolicyTab(APIModel):
    """
    Data for the Payroll Variance tab (policy-level summary row).
    Sourced from v_payroll_variance_policy_latest.
    """
    policy_id:                  int
    as_of_date:                 Optional[date]
    est_payroll:                Optional[Decimal]
    actual_payroll_reported:    Optional[Decimal]
    reported_over_under:        Optional[Decimal]
    reported_pct:               Optional[Decimal]   # NULL when est = 0
    actual_payroll_classified:  Optional[Decimal]
    classified_over_under:      Optional[Decimal]
    classified_pct:             Optional[Decimal]   # NULL when est = 0
    ingestion_run_id:           Optional[int]
    ingestion_run_at:           Optional[datetime]


# ---------------------------------------------------------------------------
# 5. Class Code Variance tab
# ---------------------------------------------------------------------------

class ClassCodeVarianceRow(APIModel):
    """One row in the class-code breakdown table."""
    pvc_id:                 int
    state_code:             str
    class_code:             str             # e.g. "8810"
    class_description:      Optional[str]
    est_payroll:            Decimal
    actual_reported:        Decimal
    reported_over_under:    Decimal         # computed column
    reported_pct:           Optional[Decimal]
    actual_classified:      Decimal
    classified_over_under:  Decimal         # computed column
    classified_pct:         Optional[Decimal]


class ClassCodeVarianceTab(APIModel):
    policy_id:          int
    as_of_date:         Optional[date]
    rows:               list[ClassCodeVarianceRow]
    ingestion_run_id:   Optional[int]


# ---------------------------------------------------------------------------
# 6. Payroll Reports tab  (submission summary + zero + missing)
# ---------------------------------------------------------------------------

class PayrollSubmissionSummary(APIModel):
    """
    Header summary card block for the Payroll Reports tab.
    payrolls_expected is stored on the policy row; received / missing are
    derived counts from zero_payroll + missing_payroll fact tables.
    """
    payrolls_expected:  Optional[int]
    payrolls_received:  int     # count of distinct zero_payroll + payroll variance rows
    missing_count:      int     # count of unresolved missing_payroll rows
    submission_rate:    Optional[float]   # received / expected × 100; None when expected is NULL


class ZeroPayrollRow(APIModel):
    zp_id:          int
    report_date:    date
    zero_reason:    str
    other_reason:   Optional[str]
    payroll_vendor: Optional[str]
    sprs_enabled:   bool
    agency_name:    Optional[str]


class MissingPayrollRow(APIModel):
    mp_id:          int
    check_date:     date
    days_since_due: int
    notice_instance:int
    payroll_vendor: Optional[str]
    sprs_enabled:   bool
    payment_cycle:  Optional[str]
    resolved_at:    Optional[datetime]


class PayrollReportsTab(APIModel):
    policy_id:          int
    summary:            PayrollSubmissionSummary
    zero_payrolls:      list[ZeroPayrollRow]
    missing_payrolls:   list[MissingPayrollRow]


# ---------------------------------------------------------------------------
# 7. AI Analysis tab
# ---------------------------------------------------------------------------

class AIAnalysisTab(APIModel):
    policy_id:      int
    policy_number:  str
    narrative:      Optional[str]   # NULL when analysis not yet generated
    generated_at:   Optional[datetime]
    status:         str             # "ready" | "generating" | "not_available"
