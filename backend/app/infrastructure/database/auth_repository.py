"""PostgreSQL repository for authentication workflows."""

from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from datetime import datetime

from app.domain.auth.entities import AuthRole, AuthUser, StoredRefreshToken


class PostgresAuthRepository:
    """PostgreSQL implementation for authentication persistence."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def get_user_by_identifier(self, identifier: str) -> AuthUser | None:
        """Return an active user by email or document number.

        Args:
            identifier: Email address or document number entered at login.

        Returns:
            AuthUser | None: User with roles when found.
        """

        row = self.session.execute(
            text(
                """
                SELECT
                    id,
                    email,
                    name,
                    document_number,
                    password_hash,
                    must_change_password,
                    password_changed_at
                FROM users
                WHERE active = TRUE
                  AND deleted_at IS NULL
                  AND (
                    LOWER(email) = :identifier
                    OR LOWER(COALESCE(document_number, '')) = :identifier
                  )
                LIMIT 1
                """
            ),
            {"identifier": identifier},
        ).mappings().first()
        return self._map_user(row) if row is not None else None

    def get_user_by_id(self, user_id: int) -> AuthUser | None:
        """Return an active user by internal identifier.

        Args:
            user_id: Internal user identifier.

        Returns:
            AuthUser | None: User with roles when found.
        """

        row = self.session.execute(
            text(
                """
                SELECT
                    id,
                    email,
                    name,
                    document_number,
                    password_hash,
                    must_change_password,
                    password_changed_at
                FROM users
                WHERE id = :user_id
                  AND active = TRUE
                  AND deleted_at IS NULL
                LIMIT 1
                """
            ),
            {"user_id": user_id},
        ).mappings().first()
        return self._map_user(row) if row is not None else None

    def mark_successful_login(self, user_id: int) -> None:
        """Update last-login metadata after a successful login.

        Args:
            user_id: Internal user identifier.
        """

        self.session.execute(
            text(
                """
                UPDATE users
                SET last_login_at = NOW(), updated_by_user_id = id
                WHERE id = :user_id
                """
            ),
            {"user_id": user_id},
        )
        self.session.commit()

    def update_password(self, user_id: int, password_hash: str) -> AuthUser:
        """Persist a new password hash and clear mandatory password change.

        Args:
            user_id: Internal user identifier.
            password_hash: New bcrypt password hash.

        Returns:
            AuthUser: Updated user profile.
        """

        self.session.execute(
            text(
                """
                UPDATE users
                SET
                    password_hash = :password_hash,
                    must_change_password = FALSE,
                    password_changed_at = NOW(),
                    updated_by_user_id = id
                WHERE id = :user_id
                  AND active = TRUE
                  AND deleted_at IS NULL
                """
            ),
            {"user_id": user_id, "password_hash": password_hash},
        )
        self.session.commit()
        user = self.get_user_by_id(user_id)
        if user is None:
            raise ValueError("User was not found after password update.")
        return user

    def create_refresh_token(
        self,
        user_id: int,
        token_hash: str,
        expires_at: datetime,
    ) -> None:
        """Persist a hashed refresh token.

        Args:
            user_id: Owner user identifier.
            token_hash: SHA-256 hash of the raw refresh token.
            expires_at: Refresh token expiration timestamp.
        """

        self.session.execute(
            text(
                """
                INSERT INTO auth_refresh_token (
                    user_id,
                    token_hash,
                    expires_at,
                    created_by_user_id
                )
                VALUES (
                    :user_id,
                    :token_hash,
                    :expires_at,
                    :user_id
                )
                """
            ),
            {"user_id": user_id, "token_hash": token_hash, "expires_at": expires_at},
        )
        self.session.commit()

    def get_refresh_token(self, token_hash: str) -> StoredRefreshToken | None:
        """Return an active, non-expired refresh token by hash.

        Args:
            token_hash: SHA-256 hash of the raw refresh token.

        Returns:
            StoredRefreshToken | None: Refresh token when valid.
        """

        row = self.session.execute(
            text(
                """
                SELECT id, user_id, token_hash, expires_at
                FROM auth_refresh_token
                WHERE token_hash = :token_hash
                  AND active = TRUE
                  AND revoked_at IS NULL
                  AND deleted_at IS NULL
                  AND expires_at > NOW()
                LIMIT 1
                """
            ),
            {"token_hash": token_hash},
        ).mappings().first()
        if row is None:
            return None
        return StoredRefreshToken(
            id=int(row["id"]),
            user_id=int(row["user_id"]),
            token_hash=row["token_hash"],
            expires_at=row["expires_at"],
        )

    def revoke_refresh_token(self, token_hash: str, replaced_by_token_hash: str | None = None) -> None:
        """Revoke one refresh token.

        Args:
            token_hash: SHA-256 hash of the raw refresh token.
            replaced_by_token_hash: Hash of the rotated replacement token.
        """

        self.session.execute(
            text(
                """
                UPDATE auth_refresh_token
                SET
                    revoked_at = NOW(),
                    active = FALSE,
                    replaced_by_token_hash = :replaced_by_token_hash,
                    updated_at = NOW()
                WHERE token_hash = :token_hash
                  AND revoked_at IS NULL
                """
            ),
            {
                "token_hash": token_hash,
                "replaced_by_token_hash": replaced_by_token_hash,
            },
        )
        self.session.commit()

    def revoke_user_refresh_tokens(self, user_id: int) -> None:
        """Revoke all active refresh tokens owned by one user."""

        self.session.execute(
            text(
                """
                UPDATE auth_refresh_token
                SET revoked_at = NOW(), active = FALSE, updated_at = NOW()
                WHERE user_id = :user_id
                  AND active = TRUE
                  AND revoked_at IS NULL
                """
            ),
            {"user_id": user_id},
        )
        self.session.commit()

    def has_recent_password_reset_request(self, user_id: int, requested_after: datetime) -> bool:
        """Return whether a password recovery request exists after a boundary.

        Args:
            user_id: Owner user identifier.
            requested_after: Lower creation-time boundary used for throttling.

        Returns:
            bool: True when a recent request exists.
        """

        row = self.session.execute(
            text(
                """
                SELECT 1
                FROM auth_password_reset_token
                WHERE user_id = :user_id
                  AND created_at >= :requested_after
                  AND deleted_at IS NULL
                LIMIT 1
                """
            ),
            {"user_id": user_id, "requested_after": requested_after},
        ).first()
        return row is not None

    def invalidate_user_password_reset_tokens(self, user_id: int) -> None:
        """Invalidate active recovery tokens owned by one user.

        Args:
            user_id: Owner user identifier.
        """

        self.session.execute(
            text(
                """
                UPDATE auth_password_reset_token
                SET active = FALSE, updated_at = NOW()
                WHERE user_id = :user_id
                  AND active = TRUE
                  AND used_at IS NULL
                  AND deleted_at IS NULL
                """
            ),
            {"user_id": user_id},
        )
        self.session.commit()

    def create_password_reset_token(
        self,
        user_id: int,
        token_hash: str,
        expires_at: datetime,
    ) -> None:
        """Persist a hashed one-time recovery token.

        Args:
            user_id: Owner user identifier.
            token_hash: SHA-256 hash of the raw recovery token.
            expires_at: Recovery token expiration timestamp.
        """

        self.session.execute(
            text(
                """
                INSERT INTO auth_password_reset_token (
                    user_id,
                    token_hash,
                    expires_at,
                    created_by_user_id
                )
                VALUES (
                    :user_id,
                    :token_hash,
                    :expires_at,
                    :user_id
                )
                """
            ),
            {"user_id": user_id, "token_hash": token_hash, "expires_at": expires_at},
        )
        self.session.commit()

    def revoke_password_reset_token(self, token_hash: str) -> None:
        """Revoke one recovery token after an email-delivery failure.

        Args:
            token_hash: SHA-256 hash of the raw recovery token.
        """

        self.session.execute(
            text(
                """
                UPDATE auth_password_reset_token
                SET active = FALSE, updated_at = NOW()
                WHERE token_hash = :token_hash
                  AND used_at IS NULL
                """
            ),
            {"token_hash": token_hash},
        )
        self.session.commit()

    def get_user_by_password_reset_token(self, token_hash: str) -> AuthUser | None:
        """Return the user represented by an active, unexpired recovery token.

        Args:
            token_hash: SHA-256 hash of the raw recovery token.

        Returns:
            AuthUser | None: Token owner when the token can still be used.
        """

        row = self.session.execute(
            text(
                """
                SELECT
                    u.id,
                    u.email,
                    u.name,
                    u.document_number,
                    u.password_hash,
                    u.must_change_password,
                    u.password_changed_at
                FROM auth_password_reset_token token
                JOIN users u ON u.id = token.user_id
                WHERE token.token_hash = :token_hash
                  AND token.active = TRUE
                  AND token.used_at IS NULL
                  AND token.expires_at > NOW()
                  AND token.deleted_at IS NULL
                  AND u.active = TRUE
                  AND u.deleted_at IS NULL
                LIMIT 1
                """
            ),
            {"token_hash": token_hash},
        ).mappings().first()
        return self._map_user(row) if row is not None else None

    def reset_password_with_token(self, token_hash: str, password_hash: str) -> AuthUser | None:
        """Atomically consume a recovery token, update password, and revoke sessions.

        Args:
            token_hash: SHA-256 hash of the raw recovery token.
            password_hash: New bcrypt password hash.

        Returns:
            AuthUser | None: Updated user, or None when the token lost validity.
        """

        token_row = self.session.execute(
            text(
                """
                SELECT token.id, token.user_id
                FROM auth_password_reset_token token
                JOIN users u ON u.id = token.user_id
                WHERE token.token_hash = :token_hash
                  AND token.active = TRUE
                  AND token.used_at IS NULL
                  AND token.expires_at > NOW()
                  AND token.deleted_at IS NULL
                  AND u.active = TRUE
                  AND u.deleted_at IS NULL
                FOR UPDATE OF token
                """
            ),
            {"token_hash": token_hash},
        ).mappings().first()
        if token_row is None:
            self.session.rollback()
            return None

        user_id = int(token_row["user_id"])
        token_id = int(token_row["id"])
        self.session.execute(
            text(
                """
                UPDATE users
                SET
                    password_hash = :password_hash,
                    must_change_password = FALSE,
                    password_changed_at = NOW(),
                    updated_by_user_id = id
                WHERE id = :user_id
                """
            ),
            {"user_id": user_id, "password_hash": password_hash},
        )
        self.session.execute(
            text(
                """
                UPDATE auth_refresh_token
                SET revoked_at = NOW(), active = FALSE, updated_at = NOW()
                WHERE user_id = :user_id
                  AND active = TRUE
                  AND revoked_at IS NULL
                """
            ),
            {"user_id": user_id},
        )
        self.session.execute(
            text(
                """
                UPDATE auth_password_reset_token
                SET
                    active = FALSE,
                    used_at = CASE WHEN id = :token_id THEN NOW() ELSE used_at END,
                    updated_at = NOW(),
                    updated_by_user_id = :user_id
                WHERE user_id = :user_id
                  AND active = TRUE
                  AND deleted_at IS NULL
                """
            ),
            {"token_id": token_id, "user_id": user_id},
        )
        self.session.commit()
        return self.get_user_by_id(user_id)

    def _map_user(self, row: Any) -> AuthUser:
        """Convert a SQL user row into an auth domain entity.

        Args:
            row: SQLAlchemy row mapping.

        Returns:
            AuthUser: User profile with active roles.
        """

        roles = self._get_roles(int(row["id"]))
        return AuthUser(
            id=int(row["id"]),
            email=row["email"],
            name=row["name"],
            document_number=row["document_number"],
            password_hash=row["password_hash"],
            must_change_password=bool(row["must_change_password"]),
            password_changed_at=row["password_changed_at"],
            roles=roles,
        )

    def _get_roles(self, user_id: int) -> list[AuthRole]:
        """Return active role assignments for one user.

        Args:
            user_id: Internal user identifier.

        Returns:
            list[AuthRole]: Active role assignments.
        """

        rows = self.session.execute(
            text(
                """
                SELECT
                    ar.id AS assignment_id,
                    r.id,
                    r.name,
                    d.id AS department_id,
                    d.name AS department_name,
                    d.department_parent AS department_parent_id,
                    d.department_type_id,
                    d.headquarter_id
                FROM assigned_roles ar
                JOIN roles r ON r.id = ar.role_id
                JOIN department d ON d.id = ar.department_id
                WHERE ar.user_id = :user_id
                  AND ar.active = TRUE
                  AND ar.deleted_at IS NULL
                  AND r.active = TRUE
                  AND r.deleted_at IS NULL
                  AND d.active = TRUE
                  AND d.deleted_at IS NULL
                ORDER BY r.name, d.name
                """
            ),
            {"user_id": user_id},
        ).mappings().all()
        return [
            AuthRole(
                id=int(row["id"]),
                name=row["name"],
                department_id=int(row["department_id"]),
                department_name=row["department_name"],
                department_parent_id=(
                    int(row["department_parent_id"]) if row["department_parent_id"] is not None else None
                ),
                department_type_id=(
                    int(row["department_type_id"]) if row["department_type_id"] is not None else None
                ),
                headquarter_id=int(row["headquarter_id"]) if row["headquarter_id"] is not None else None,
                assignment_id=int(row["assignment_id"]),
            )
            for row in rows
        ]
