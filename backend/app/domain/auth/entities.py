"""Domain entities used by authentication workflows."""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class AuthRole:
    """Role assigned to an authenticated user.

    Attributes:
        id: Role identifier.
        assignment_id: Unique identifier of the user-role-department assignment.
        name: Role display name.
        department_id: Department where the role applies.
        department_name: Department display name.
        department_parent_id: Parent department identifier, when available.
        department_type_id: Department type identifier.
        headquarter_id: Headquarters or sectional identifier for the role scope.
    """

    id: int
    name: str
    department_id: int
    department_name: str
    department_parent_id: int | None = None
    department_type_id: int | None = None
    headquarter_id: int | None = None
    assignment_id: int | None = None


@dataclass(frozen=True)
class AuthUser:
    """Authenticated user profile used by security checks and frontend session.

    Attributes:
        id: Internal user identifier.
        email: User email.
        name: User full name.
        document_number: User document number, when available.
        password_hash: Stored bcrypt password hash.
        must_change_password: Whether the user must change the initial password.
        password_changed_at: Last password-change timestamp.
        roles: Active role assignments.
    """

    id: int
    email: str
    name: str
    document_number: str | None
    password_hash: str | None
    must_change_password: bool
    password_changed_at: datetime | None
    roles: list[AuthRole]


@dataclass(frozen=True)
class AuthenticatedSession:
    """JWT session returned after login or password change.

    Attributes:
        access_token: Signed JWT access token.
        refresh_token: Opaque refresh token returned only once to the client.
        token_type: Token type used by HTTP Authorization.
        expires_in: Access token lifetime in seconds.
        refresh_expires_in: Refresh token lifetime in seconds.
        must_change_password: Whether the frontend must redirect to password change.
        user: Authenticated user profile.
    """

    access_token: str
    refresh_token: str
    token_type: str
    expires_in: int
    refresh_expires_in: int
    must_change_password: bool
    user: AuthUser


@dataclass(frozen=True)
class StoredRefreshToken:
    """Refresh token metadata loaded from persistence.

    Attributes:
        id: Refresh token row identifier.
        user_id: Owner user identifier.
        token_hash: SHA-256 hash of the raw refresh token.
        expires_at: Expiration timestamp.
    """

    id: int
    user_id: int
    token_hash: str
    expires_at: datetime
