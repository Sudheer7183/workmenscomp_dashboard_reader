"""
AuditAI · Reference Data Schemas
===================================
Carriers, agencies, class codes, and users.
These are mostly read-heavy; writes happen rarely (admin tooling or ingestion).
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional
from app.schemas import APIModel


# ---------------------------------------------------------------------------
# Carriers
# ---------------------------------------------------------------------------

class CarrierOut(APIModel):
    carrier_id:   int
    carrier_name: str
    carrier_code: str
    created_at:   datetime
    updated_at:   datetime


class CarrierCreate(APIModel):
    carrier_name: str
    carrier_code: str


class CarrierUpdate(APIModel):
    carrier_name: Optional[str] = None
    carrier_code: Optional[str] = None


# ---------------------------------------------------------------------------
# Agencies
# ---------------------------------------------------------------------------

class AgencyOut(APIModel):
    agency_id:     int
    agency_name:   str
    primary_state: Optional[str]
    created_at:    datetime
    updated_at:    datetime


class AgencyCreate(APIModel):
    agency_name:   str
    primary_state: Optional[str] = None


# ---------------------------------------------------------------------------
# Class codes
# ---------------------------------------------------------------------------

class ClassCodeOut(APIModel):
    class_code_id:  int
    code:           str
    description:    Optional[str]
    industry_group: Optional[str]
    updated_at:     datetime


class ClassCodeCreate(APIModel):
    code:           str
    description:    Optional[str] = None
    industry_group: Optional[str] = None


# ---------------------------------------------------------------------------
# Users  (read-only for now; writes added with RBAC pass)
# ---------------------------------------------------------------------------

class UserOut(APIModel):
    user_id:    str     # UUID stored as text
    email:      str
    full_name:  str
    carrier_id: Optional[int]
    role:       str     # Admin | Auditor | Reviewer
    is_active:  bool
    created_at: datetime
    updated_at: datetime
