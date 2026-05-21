"""
AuditAI · FastAPI Dependencies
================================
Provides reusable Depends() callables for:
  - get_pool   — injects the asyncpg pool from app.state
  - get_conn   — acquires a connection from the pool for one request
  - PaginationParams — common limit/offset query parameters
"""

from typing import Annotated, AsyncGenerator
from fastapi import Depends, Query, Request
import asyncpg


# ---------------------------------------------------------------------------
# Pool dependency
# ---------------------------------------------------------------------------

def get_pool(request: Request) -> asyncpg.Pool:
    """Return the connection pool stored on app.state."""
    return request.app.state.pool


# ---------------------------------------------------------------------------
# Per-request connection dependency
# ---------------------------------------------------------------------------

async def get_conn(
    pool: Annotated[asyncpg.Pool, Depends(get_pool)],
) -> AsyncGenerator[asyncpg.Connection, None]:
    """
    Acquire one connection from the pool for the duration of the request.
    Automatically released when the request completes (success or error).
    """
    async with pool.acquire() as conn:
        yield conn


# ---------------------------------------------------------------------------
# Pagination dependency
# ---------------------------------------------------------------------------

class PaginationParams:
    def __init__(
        self,
        limit:  int = Query(default=50,  ge=1,  le=500,  description="Max rows to return"),
        offset: int = Query(default=0,   ge=0,           description="Row offset for pagination"),
    ):
        self.limit  = limit
        self.offset = offset


PoolDep = Annotated[asyncpg.Pool,       Depends(get_pool)]
ConnDep = Annotated[asyncpg.Connection, Depends(get_conn)]
PageDep = Annotated[PaginationParams,   Depends(PaginationParams)]
