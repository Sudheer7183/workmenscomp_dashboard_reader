"""
AuditAI · Reference Data Router
==================================
CRUD-lite endpoints for the static reference tables that the rest of the
application reads frequently.

Endpoints
---------
Carriers
  GET    /carriers                  → List all active carriers
  GET    /carriers/{carrier_id}     → Get one carrier
  POST   /carriers                  → Create carrier
  PATCH  /carriers/{carrier_id}     → Update carrier name / code
  DELETE /carriers/{carrier_id}     → Soft-delete carrier

Agencies
  GET    /agencies                  → List all active agencies
  GET    /agencies/{agency_id}      → Get one agency
  POST   /agencies                  → Create agency

Class Codes
  GET    /class-codes               → List class codes (with optional search)
  GET    /class-codes/{code}        → Look up by code string (e.g. "8810")
  POST   /class-codes               → Upsert a class code

Users
  GET    /users                     → List users (optionally scoped to carrier)
  GET    /users/{user_id}           → Get one user
"""

from typing import Optional
from fastapi import APIRouter, HTTPException, Query
import asyncpg

from app.dependencies import ConnDep, PageDep
from app.schemas.reference import (
    CarrierOut, CarrierCreate, CarrierUpdate,
    AgencyOut, AgencyCreate,
    ClassCodeOut, ClassCodeCreate,
    UserOut,
)

router = APIRouter(tags=["Reference Data"])


# ===========================================================================
# CARRIERS
# ===========================================================================

carriers_router = APIRouter(prefix="/carriers")


@carriers_router.get("", response_model=list[CarrierOut], summary="List all active carriers")
async def list_carriers(conn: ConnDep):
    """Returns all carriers where deleted_at IS NULL, ordered by carrier_name."""
    rows = await conn.fetch(
        """
        SELECT carrier_id, carrier_name, carrier_code, created_at, updated_at
        FROM auditai.carriers
        WHERE deleted_at IS NULL
        ORDER BY carrier_name
        """
    )
    return [CarrierOut(**dict(r)) for r in rows]


@carriers_router.get("/{carrier_id}", response_model=CarrierOut, summary="Get one carrier")
async def get_carrier(carrier_id: int, conn: ConnDep):
    row = await conn.fetchrow(
        """
        SELECT carrier_id, carrier_name, carrier_code, created_at, updated_at
        FROM auditai.carriers
        WHERE carrier_id = $1 AND deleted_at IS NULL
        """,
        carrier_id,
    )
    if row is None:
        raise HTTPException(status_code=404, detail=f"Carrier {carrier_id} not found.")
    return CarrierOut(**dict(row))


@carriers_router.post(
    "",
    response_model=CarrierOut,
    status_code=201,
    summary="Create a new carrier",
)
async def create_carrier(payload: CarrierCreate, conn: ConnDep):
    """Creates a new carrier row. carrier_code must be unique."""
    try:
        row = await conn.fetchrow(
            """
            INSERT INTO auditai.carriers (carrier_name, carrier_code)
            VALUES ($1, $2)
            RETURNING carrier_id, carrier_name, carrier_code, created_at, updated_at
            """,
            payload.carrier_name,
            payload.carrier_code.upper(),
        )
    except asyncpg.UniqueViolationError:
        raise HTTPException(
            status_code=409,
            detail=f"Carrier code '{payload.carrier_code}' already exists.",
        )
    return CarrierOut(**dict(row))


@carriers_router.patch(
    "/{carrier_id}",
    response_model=CarrierOut,
    summary="Update carrier name or code",
)
async def update_carrier(carrier_id: int, payload: CarrierUpdate, conn: ConnDep):
    row = await conn.fetchrow(
        "SELECT * FROM auditai.carriers WHERE carrier_id = $1 AND deleted_at IS NULL",
        carrier_id,
    )
    if row is None:
        raise HTTPException(status_code=404, detail=f"Carrier {carrier_id} not found.")

    new_name = payload.carrier_name or row["carrier_name"]
    new_code = (payload.carrier_code or row["carrier_code"]).upper()

    try:
        updated = await conn.fetchrow(
            """
            UPDATE auditai.carriers
            SET carrier_name = $2, carrier_code = $3
            WHERE carrier_id = $1
            RETURNING carrier_id, carrier_name, carrier_code, created_at, updated_at
            """,
            carrier_id, new_name, new_code,
        )
    except asyncpg.UniqueViolationError:
        raise HTTPException(
            status_code=409,
            detail=f"Carrier code '{new_code}' already exists.",
        )
    return CarrierOut(**dict(updated))


@carriers_router.delete(
    "/{carrier_id}",
    status_code=204,
    summary="Soft-delete a carrier",
)
async def delete_carrier(carrier_id: int, conn: ConnDep):
    row = await conn.fetchrow(
        "SELECT 1 FROM auditai.carriers WHERE carrier_id = $1 AND deleted_at IS NULL",
        carrier_id,
    )
    if row is None:
        raise HTTPException(status_code=404, detail=f"Carrier {carrier_id} not found.")

    await conn.execute(
        "UPDATE auditai.carriers SET deleted_at = now() WHERE carrier_id = $1",
        carrier_id,
    )


# ===========================================================================
# AGENCIES
# ===========================================================================

agencies_router = APIRouter(prefix="/agencies")


@agencies_router.get("", response_model=list[AgencyOut], summary="List all active agencies")
async def list_agencies(
    conn:  ConnDep,
    state: Optional[str] = Query(None, max_length=2, description="Filter by primary_state"),
):
    params: list = []
    where = "WHERE deleted_at IS NULL"
    if state:
        where += " AND primary_state = $1"
        params.append(state.upper())

    rows = await conn.fetch(
        f"""
        SELECT agency_id, agency_name, primary_state, created_at, updated_at
        FROM auditai.agencies
        {where}
        ORDER BY agency_name
        """,
        *params,
    )
    return [AgencyOut(**dict(r)) for r in rows]


@agencies_router.get("/{agency_id}", response_model=AgencyOut, summary="Get one agency")
async def get_agency(agency_id: int, conn: ConnDep):
    row = await conn.fetchrow(
        """
        SELECT agency_id, agency_name, primary_state, created_at, updated_at
        FROM auditai.agencies
        WHERE agency_id = $1 AND deleted_at IS NULL
        """,
        agency_id,
    )
    if row is None:
        raise HTTPException(status_code=404, detail=f"Agency {agency_id} not found.")
    return AgencyOut(**dict(row))


@agencies_router.post(
    "",
    response_model=AgencyOut,
    status_code=201,
    summary="Create a new agency",
)
async def create_agency(payload: AgencyCreate, conn: ConnDep):
    row = await conn.fetchrow(
        """
        INSERT INTO auditai.agencies (agency_name, primary_state)
        VALUES ($1, $2)
        RETURNING agency_id, agency_name, primary_state, created_at, updated_at
        """,
        payload.agency_name,
        payload.primary_state.upper() if payload.primary_state else None,
    )
    return AgencyOut(**dict(row))


# ===========================================================================
# CLASS CODES
# ===========================================================================

class_codes_router = APIRouter(prefix="/class-codes")


@class_codes_router.get(
    "",
    response_model=list[ClassCodeOut],
    summary="List class codes",
)
async def list_class_codes(
    conn:       ConnDep,
    q:          Optional[str] = Query(None, description="Search code or description"),
    group:      Optional[str] = Query(None, description="Filter by industry_group"),
    limit:      int           = Query(100, ge=1, le=1000),
):
    """
    Returns WC class code reference rows.
    Supports free-text search across code and description,
    and filter by industry_group.

    Results are cached in Redis at ref:class_codes (see schema Redis strategy).
    """
    conditions: list[str] = []
    params: list = []
    idx = 1

    if q:
        conditions.append(f"(code ILIKE ${idx} OR description ILIKE ${idx})")
        params.append(f"%{q}%"); idx += 1

    if group:
        conditions.append(f"industry_group = ${idx}")
        params.append(group); idx += 1

    where_sql = ("WHERE " + " AND ".join(conditions)) if conditions else ""

    rows = await conn.fetch(
        f"""
        SELECT class_code_id, code, description, industry_group, updated_at
        FROM auditai.class_codes
        {where_sql}
        ORDER BY code
        LIMIT ${idx}
        """,
        *params, limit,
    )
    return [ClassCodeOut(**dict(r)) for r in rows]


@class_codes_router.get(
    "/{code}",
    response_model=ClassCodeOut,
    summary="Look up a class code by code string",
)
async def get_class_code(code: str, conn: ConnDep):
    row = await conn.fetchrow(
        """
        SELECT class_code_id, code, description, industry_group, updated_at
        FROM auditai.class_codes
        WHERE code = $1
        """,
        code,
    )
    if row is None:
        raise HTTPException(status_code=404, detail=f"Class code '{code}' not found.")
    return ClassCodeOut(**dict(row))


@class_codes_router.post(
    "",
    response_model=ClassCodeOut,
    status_code=201,
    summary="Upsert a class code",
)
async def upsert_class_code(payload: ClassCodeCreate, conn: ConnDep):
    """
    Insert or update a class code.
    Used by the ingestion pipeline to register new codes found in uploaded files.
    ON CONFLICT (code) updates description and industry_group if provided.
    """
    row = await conn.fetchrow(
        """
        INSERT INTO auditai.class_codes (code, description, industry_group)
        VALUES ($1, $2, $3)
        ON CONFLICT (code) DO UPDATE
            SET description    = EXCLUDED.description,
                industry_group = EXCLUDED.industry_group,
                updated_at     = now()
        RETURNING class_code_id, code, description, industry_group, updated_at
        """,
        payload.code,
        payload.description,
        payload.industry_group,
    )
    return ClassCodeOut(**dict(row))


# ===========================================================================
# USERS  (read-only until RBAC pass)
# ===========================================================================

users_router = APIRouter(prefix="/users")


@users_router.get("", response_model=list[UserOut], summary="List users")
async def list_users(
    conn:       ConnDep,
    carrier_id: Optional[int] = Query(None, description="Scope to a specific carrier"),
    role:       Optional[str] = Query(None, description="Admin|Auditor|Reviewer"),
    is_active:  Optional[bool] = Query(True),
):
    conditions = ["TRUE"]
    params: list = []
    idx = 1

    if carrier_id is not None:
        conditions.append(f"carrier_id = ${idx}")
        params.append(carrier_id); idx += 1

    if role:
        conditions.append(f"role = ${idx}")
        params.append(role); idx += 1

    if is_active is not None:
        conditions.append(f"is_active = ${idx}")
        params.append(is_active); idx += 1

    where_sql = "WHERE " + " AND ".join(conditions)

    rows = await conn.fetch(
        f"""
        SELECT
            user_id::TEXT, email, full_name, carrier_id,
            role, is_active, created_at, updated_at
        FROM auditai.users
        {where_sql}
        ORDER BY full_name
        """,
        *params,
    )
    return [UserOut(**dict(r)) for r in rows]


@users_router.get("/{user_id}", response_model=UserOut, summary="Get one user")
async def get_user(user_id: str, conn: ConnDep):
    row = await conn.fetchrow(
        """
        SELECT
            user_id::TEXT, email, full_name, carrier_id,
            role, is_active, created_at, updated_at
        FROM auditai.users
        WHERE user_id = $1
        """,
        user_id,
    )
    if row is None:
        raise HTTPException(status_code=404, detail=f"User {user_id} not found.")
    return UserOut(**dict(row))


# ===========================================================================
# Mount sub-routers onto the main reference router
# ===========================================================================

router.include_router(carriers_router)
router.include_router(agencies_router)
router.include_router(class_codes_router)
router.include_router(users_router)
