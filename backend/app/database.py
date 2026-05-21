"""
AuditAI · Database Connection Layer
====================================
Uses asyncpg for async PostgreSQL access.
The pool is stored on app.state.pool and accessed via the `get_pool` dependency.

Environment variables (loaded from .env via python-dotenv or your config system):
  DATABASE_URL  — postgresql://user:password@host:5432/auditai
  DB_MIN_POOL   — minimum pool connections (default: 2)
  DB_MAX_POOL   — maximum pool connections (default: 10)

The schema search_path is forced to 'auditai,public' on every acquired connection
so queries can reference tables without the schema prefix.
"""

import os
import logging
import asyncpg

logger = logging.getLogger(__name__)

DATABASE_URL: str = os.getenv("DATABASE_URL", "postgresql://auditai:auditai@localhost:5432/auditai")
DB_MIN_POOL: int  = int(os.getenv("DB_MIN_POOL", "2"))
DB_MAX_POOL: int  = int(os.getenv("DB_MAX_POOL", "10"))


async def _init_connection(conn: asyncpg.Connection) -> None:
    """Run once per new physical connection — force schema search path."""
    await conn.execute("SET search_path = auditai, public;")


async def create_pool() -> asyncpg.Pool:
    """Create and return the asyncpg connection pool."""
    pool = await asyncpg.create_pool(
        dsn=DATABASE_URL,
        min_size=DB_MIN_POOL,
        max_size=DB_MAX_POOL,
        init=_init_connection,
        statement_cache_size=200,
    )
    logger.info("asyncpg pool created (min=%d, max=%d)", DB_MIN_POOL, DB_MAX_POOL)
    return pool


async def close_pool(pool: asyncpg.Pool) -> None:
    """Gracefully close the pool."""
    await pool.close()
    logger.info("asyncpg pool closed")
