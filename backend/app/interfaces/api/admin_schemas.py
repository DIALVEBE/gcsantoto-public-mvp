"""HTTP schemas for administrator endpoints."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class AdminUserCreateIn(BaseModel):
    """Fields required to create one local user."""

    document_type: str = "Cédula de ciudadanía"
    document_number: str = Field(min_length=3, max_length=30)
    email: str = Field(min_length=5, max_length=255)
    name: str = Field(min_length=2, max_length=150)


class AdminUserUpdateIn(AdminUserCreateIn):
    """Editable user profile and activation state."""

    active: bool = True


class AdminRoleAssignmentIn(BaseModel):
    """Scoped role selected by an administrator."""

    role_id: int = Field(gt=0)
    department_id: int = Field(gt=0)


class AdminMessageOut(BaseModel):
    """Simple operation confirmation."""

    message: str


class AdminAcademicEntityIn(BaseModel):
    """Validated wrapper for one allowlisted academic structure entity."""

    data: dict[str, Any]


class AdminAcademicStatusIn(BaseModel):
    """Activation state applied without physically deleting academic history."""

    active: bool
