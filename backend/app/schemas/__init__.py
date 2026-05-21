"""
AuditAI · Shared Schema Base Classes
"""

from pydantic import BaseModel, ConfigDict


class APIModel(BaseModel):
    """Base model: ORM mode enabled."""
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )


class PaginatedResponse(APIModel):
    total:  int
    limit:  int
    offset: int
