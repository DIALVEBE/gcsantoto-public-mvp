"""Administrator-only HTTP endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status

from app.application.use_cases.admin import AdminUseCases, AdminValidationError
from app.domain.auth.entities import AuthUser
from app.interfaces.api.admin_schemas import (
    AdminAcademicEntityIn,
    AdminAcademicStatusIn,
    AdminMessageOut,
    AdminRoleAssignmentIn,
    AdminUserCreateIn,
    AdminUserUpdateIn,
)
from app.interfaces.api.dependencies import get_admin_use_cases, require_roles


router = APIRouter(prefix="/admin", tags=["Administration"])
AdminUser = Annotated[AuthUser, Depends(require_roles("Admin"))]


def _handle(action):
    """Translate administrator validation failures into HTTP 400 responses."""

    try:
        return action()
    except AdminValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/summary")
def get_summary(_: AdminUser, use_cases: Annotated[AdminUseCases, Depends(get_admin_use_cases)]):
    """Return dashboard counts visible only to administrators."""

    return use_cases.get_summary()


@router.get("/users")
def list_users(_: AdminUser, use_cases: Annotated[AdminUseCases, Depends(get_admin_use_cases)],
               search: str | None = Query(default=None, max_length=150), active: bool | None = None):
    """List users with role assignments and optional filters."""

    return use_cases.list_users(search, active)


@router.post("/users", status_code=status.HTTP_201_CREATED)
def create_user(payload: AdminUserCreateIn, current: AdminUser,
                use_cases: Annotated[AdminUseCases, Depends(get_admin_use_cases)]):
    """Create a user whose initial password is the document number."""

    return _handle(lambda: use_cases.create_user(payload.model_dump(), current.id))


@router.put("/users/{user_id}")
def update_user(user_id: int, payload: AdminUserUpdateIn, current: AdminUser,
                use_cases: Annotated[AdminUseCases, Depends(get_admin_use_cases)]):
    """Update a user profile or activation state."""

    return _handle(lambda: use_cases.update_user(user_id, payload.model_dump(), current.id))


@router.post("/users/{user_id}/reset-password", response_model=AdminMessageOut)
def reset_user_password(user_id: int, current: AdminUser,
                        use_cases: Annotated[AdminUseCases, Depends(get_admin_use_cases)]):
    """Reset the password to the document and revoke active sessions."""

    _handle(lambda: use_cases.reset_user_password(user_id, current.id))
    return AdminMessageOut(message="Password reset to document number; change required on next login.")


@router.get("/roles")
def list_roles(_: AdminUser, use_cases: Annotated[AdminUseCases, Depends(get_admin_use_cases)]):
    """List roles available for assignment."""

    return use_cases.list_roles()


@router.get("/departments")
def list_departments(_: AdminUser, use_cases: Annotated[AdminUseCases, Depends(get_admin_use_cases)]):
    """List institutional scopes available for role assignments."""

    return use_cases.list_departments()


@router.post("/users/{user_id}/roles", status_code=status.HTTP_201_CREATED)
def assign_role(user_id: int, payload: AdminRoleAssignmentIn, current: AdminUser,
                use_cases: Annotated[AdminUseCases, Depends(get_admin_use_cases)]):
    """Assign or reactivate a role in one institutional unit."""

    return _handle(lambda: use_cases.assign_role(user_id, payload.role_id, payload.department_id, current.id))


@router.delete("/users/{user_id}/roles/{assignment_id}", response_model=AdminMessageOut)
def deactivate_role(user_id: int, assignment_id: int, current: AdminUser,
                    use_cases: Annotated[AdminUseCases, Depends(get_admin_use_cases)]):
    """Soft-deactivate one user role assignment."""

    _handle(lambda: use_cases.deactivate_assignment(user_id, assignment_id, current.id))
    return AdminMessageOut(message="Role assignment deactivated.")


@router.get("/academic-structure")
def get_academic_structure(
    _: AdminUser,
    use_cases: Annotated[AdminUseCases, Depends(get_admin_use_cases)],
):
    """Return normalized academic catalogs and their parent relationships."""

    return use_cases.get_academic_structure()


@router.post("/academic/{entity_type}", status_code=status.HTTP_201_CREATED)
def create_academic_entity(
    entity_type: str,
    payload: AdminAcademicEntityIn,
    current: AdminUser,
    use_cases: Annotated[AdminUseCases, Depends(get_admin_use_cases)],
):
    """Create one allowlisted academic hierarchy or enrollment entity."""

    return _handle(lambda: use_cases.create_academic_entity(entity_type, payload.data, current.id))


@router.put("/academic/{entity_type}/{entity_id}")
def update_academic_entity(
    entity_type: str,
    entity_id: int,
    payload: AdminAcademicEntityIn,
    current: AdminUser,
    use_cases: Annotated[AdminUseCases, Depends(get_admin_use_cases)],
):
    """Update one allowlisted academic hierarchy or enrollment entity."""

    return _handle(lambda: use_cases.update_academic_entity(entity_type, entity_id, payload.data, current.id))


@router.put("/academic/{entity_type}/{entity_id}/status", response_model=AdminMessageOut)
def set_academic_entity_status(
    entity_type: str,
    entity_id: int,
    payload: AdminAcademicStatusIn,
    current: AdminUser,
    use_cases: Annotated[AdminUseCases, Depends(get_admin_use_cases)],
):
    """Activate or deactivate an academic entity without deleting history."""

    _handle(lambda: use_cases.set_academic_entity_status(entity_type, entity_id, payload.active, current.id))
    return AdminMessageOut(message="Academic entity status updated.")


@router.post("/academic-import/{entity_type}")
async def import_academic_csv(
    entity_type: str,
    current: AdminUser,
    use_cases: Annotated[AdminUseCases, Depends(get_admin_use_cases)],
    file: UploadFile = File(...),
    dry_run: bool = Query(True, description="Validate every row without persisting academic data."),
):
    """Validate or import one UTF-8 CSV file with row-level error reporting."""

    filename = file.filename or f"{entity_type}.csv"
    if not filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are accepted.")
    content = await file.read(5 * 1024 * 1024 + 1)
    return _handle(
        lambda: use_cases.import_academic_csv(entity_type, filename, content, dry_run, current.id)
    )
