"""
AuditAI · Parsers Package
===========================
Dispatch map from ``file_type`` string → ``parse_and_insert`` coroutine.

Usage in the ingestion router::

    from app.parsers import PARSER_MAP

    parser_fn = PARSER_MAP[file_type]
    rows_ok, rows_fail, errs = await parser_fn(
        conn, file_path, carrier_id, run_id, as_of_date
    )

Each ``parse_and_insert`` coroutine signature::

    async def parse_and_insert(
        conn:       asyncpg.Connection,
        file_path:  str,
        carrier_id: int,
        run_id:     int,
        as_of_date: datetime.date,
    ) -> tuple[int, int, list[dict]]:
        ...
        return rows_ingested, rows_failed, error_detail_list
"""

from .premium_var       import parse_and_insert as _pv
from .payroll_var_policy import parse_and_insert as _pvp
from .payroll_var_class  import parse_and_insert as _pvc
from .zero_payroll       import parse_and_insert as _zp
from .missing_payroll    import parse_and_insert as _mp

PARSER_MAP = {
    "premium_var":        _pv,
    "payroll_var_policy": _pvp,
    "payroll_var_class":  _pvc,
    "zero_payroll":       _zp,
    "missing_payroll":    _mp,
}

__all__ = ["PARSER_MAP"]
