"""Repository port required by authentication use cases."""

from typing import Protocol

from datetime import datetime

from app.domain.auth.entities import AuthUser, StoredRefreshToken


class AuthRepository(Protocol):
    """Persistence contract for authentication workflows."""

    def get_user_by_identifier(self, identifier: str) -> AuthUser | None:
        """Return an active user by email or document number.

        Args:
            identifier: Email address or document number entered at login.

        Returns:
            AuthUser | None: User with roles when found.
        """

    def get_user_by_id(self, user_id: int) -> AuthUser | None:
        """Return an active user by internal identifier.

        Args:
            user_id: Internal user identifier from a trusted JWT subject.

        Returns:
            AuthUser | None: User with roles when found.
        """

    def mark_successful_login(self, user_id: int) -> None:
        """Store successful login metadata.

        Args:
            user_id: Internal user identifier.
        """

    def update_password(self, user_id: int, password_hash: str) -> AuthUser:
        """Persist a new password hash and clear the mandatory-change flag.

        Args:
            user_id: Internal user identifier.
            password_hash: New bcrypt password hash.

        Returns:
            AuthUser: Updated user profile.
        """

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

    def get_refresh_token(self, token_hash: str) -> StoredRefreshToken | None:
        """Return an active refresh token by hash.

        Args:
            token_hash: SHA-256 hash of the raw refresh token.

        Returns:
            StoredRefreshToken | None: Refresh token when active and not expired.
        """

    def revoke_refresh_token(self, token_hash: str, replaced_by_token_hash: str | None = None) -> None:
        """Revoke one refresh token.

        Args:
            token_hash: SHA-256 hash of the raw refresh token.
            replaced_by_token_hash: Hash of the rotated token, when applicable.
        """

    def revoke_user_refresh_tokens(self, user_id: int) -> None:
        """Revoke all active refresh tokens for one user.

        Args:
            user_id: Owner user identifier.
        """

    def has_recent_password_reset_request(self, user_id: int, requested_after: datetime) -> bool:
        """Return whether a recovery token was recently requested.

        Args:
            user_id: Owner user identifier.
            requested_after: Lower creation-time boundary used for throttling.

        Returns:
            bool: True when a recent request exists.
        """

    def invalidate_user_password_reset_tokens(self, user_id: int) -> None:
        """Invalidate active recovery tokens owned by one user.

        Args:
            user_id: Owner user identifier.
        """

    def create_password_reset_token(
        self,
        user_id: int,
        token_hash: str,
        expires_at: datetime,
    ) -> None:
        """Persist a hashed one-time password recovery token.

        Args:
            user_id: Owner user identifier.
            token_hash: SHA-256 hash of the raw recovery token.
            expires_at: Recovery token expiration timestamp.
        """

    def revoke_password_reset_token(self, token_hash: str) -> None:
        """Revoke a recovery token after an email-delivery failure.

        Args:
            token_hash: SHA-256 hash of the raw recovery token.
        """

    def get_user_by_password_reset_token(self, token_hash: str) -> AuthUser | None:
        """Return the active user represented by a valid recovery token.

        Args:
            token_hash: SHA-256 hash of the raw recovery token.

        Returns:
            AuthUser | None: Token owner when the token is active and unexpired.
        """

    def reset_password_with_token(self, token_hash: str, password_hash: str) -> AuthUser | None:
        """Atomically consume a recovery token and replace its owner's password.

        Args:
            token_hash: SHA-256 hash of the raw recovery token.
            password_hash: New bcrypt password hash.

        Returns:
            AuthUser | None: Updated user, or None when the token is no longer valid.
        """
