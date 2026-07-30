"""Use cases for custom gcSantoto authentication."""

from datetime import UTC, datetime, timedelta
import hashlib
import logging
import secrets
from typing import Any
from urllib.parse import urlencode

import jwt

from app.application.ports.auth_repository import AuthRepository
from app.application.ports.email_sender import EmailSender
from app.application.ports.password_hasher import PasswordHasher
from app.application.ports.token_service import TokenService
from app.domain.auth.entities import AuthenticatedSession, AuthUser


class AuthenticationError(ValueError):
    """Raised when authentication or token validation fails."""


logger = logging.getLogger(__name__)


class AuthUseCases:
    """Coordinates login, current-user, and password-change workflows."""

    def __init__(
        self,
        repository: AuthRepository,
        password_hasher: PasswordHasher,
        token_service: TokenService,
        refresh_token_expire_days: int = 7,
        email_sender: EmailSender | None = None,
        frontend_reset_password_url: str = "http://127.0.0.1:5173/reset-password",
        password_reset_token_expire_minutes: int = 30,
        password_reset_min_interval_seconds: int = 60,
    ) -> None:
        self.repository = repository
        self.password_hasher = password_hasher
        self.token_service = token_service
        self.refresh_token_expire_days = refresh_token_expire_days
        self.email_sender = email_sender
        self.frontend_reset_password_url = frontend_reset_password_url
        self.password_reset_token_expire_minutes = password_reset_token_expire_minutes
        self.password_reset_min_interval_seconds = password_reset_min_interval_seconds

    def login(self, identifier: str, password: str) -> AuthenticatedSession:
        """Authenticate a user by email or document number.

        Args:
            identifier: Email or document number entered by the user.
            password: Plain password entered by the user.

        Returns:
            AuthenticatedSession: Access token and user profile.
        """

        normalized_identifier = identifier.strip().lower()
        user = self.repository.get_user_by_identifier(normalized_identifier)
        if user is None or not self.password_hasher.verify(password, user.password_hash):
            raise AuthenticationError("Invalid credentials.")

        self.repository.mark_successful_login(user.id)
        return self._build_session(user)

    def refresh_session(self, refresh_token: str) -> AuthenticatedSession:
        """Rotate a refresh token and return a fresh session.

        Args:
            refresh_token: Raw refresh token stored by the frontend.

        Returns:
            AuthenticatedSession: Fresh access token and rotated refresh token.
        """

        token_hash = self._hash_refresh_token(refresh_token)
        stored_token = self.repository.get_refresh_token(token_hash)
        if stored_token is None:
            raise AuthenticationError("Invalid or expired refresh token.")

        user = self.repository.get_user_by_id(stored_token.user_id)
        if user is None:
            raise AuthenticationError("Invalid or expired refresh token.")

        raw_refresh_token, new_hash, expires_at = self._new_refresh_token()
        self.repository.create_refresh_token(user.id, new_hash, expires_at)
        self.repository.revoke_refresh_token(token_hash, replaced_by_token_hash=new_hash)
        return self._build_session(user, raw_refresh_token=raw_refresh_token)

    def get_current_user(self, token: str) -> AuthUser:
        """Return the authenticated user represented by a JWT.

        Args:
            token: Bearer token without the `Bearer` prefix.

        Returns:
            AuthUser: Current authenticated user profile.
        """

        claims = self._decode_token(token)
        user_id = self._extract_user_id(claims)
        user = self.repository.get_user_by_id(user_id)
        if user is None:
            raise AuthenticationError("Invalid or expired token.")
        self._validate_token_password_version(claims, user)
        return user

    def change_password(
        self,
        token: str,
        current_password: str,
        new_password: str,
    ) -> AuthenticatedSession:
        """Change the password for the authenticated user.

        Args:
            token: Bearer token without the `Bearer` prefix.
            current_password: Current plain password.
            new_password: New plain password.

        Returns:
            AuthenticatedSession: Fresh access token and updated user profile.
        """

        user = self.get_current_user(token)
        if not self.password_hasher.verify(current_password, user.password_hash):
            raise AuthenticationError("Invalid credentials.")
        if self.password_hasher.verify(new_password, user.password_hash):
            raise ValueError("New password must be different from the current password.")
        self._validate_new_password(new_password)

        password_hash = self.password_hasher.hash(new_password)
        updated_user = self.repository.update_password(user.id, password_hash)
        self.repository.revoke_user_refresh_tokens(user.id)
        return self._build_session(updated_user)

    def request_password_reset(self, email: str) -> None:
        """Create and email a one-time password recovery link when the user exists.

        This method intentionally returns no account-existence information. Email
        delivery failures are logged and the generated token is revoked, while the
        public endpoint keeps the same generic response.

        Args:
            email: Institutional email entered by the user.
        """

        normalized_email = email.strip().lower()
        user = self.repository.get_user_by_identifier(normalized_email)
        if user is None or self.email_sender is None:
            return

        now = datetime.now(UTC)
        requested_after = now - timedelta(seconds=self.password_reset_min_interval_seconds)
        if self.repository.has_recent_password_reset_request(user.id, requested_after):
            return

        raw_token = secrets.token_urlsafe(48)
        token_hash = self._hash_opaque_token(raw_token)
        expires_at = now + timedelta(minutes=self.password_reset_token_expire_minutes)
        self.repository.invalidate_user_password_reset_tokens(user.id)
        self.repository.create_password_reset_token(user.id, token_hash, expires_at)

        reset_url = self._build_password_reset_url(raw_token)
        try:
            self.email_sender.send_password_reset(
                recipient_email=user.email,
                recipient_name=user.name,
                reset_url=reset_url,
                expires_in_minutes=self.password_reset_token_expire_minutes,
            )
        except Exception:
            self.repository.revoke_password_reset_token(token_hash)
            logger.exception("Password recovery email delivery failed for user_id=%s", user.id)

    def reset_password(self, raw_token: str, new_password: str) -> None:
        """Consume a recovery token and replace the owner's password.

        Args:
            raw_token: One-time recovery token received through the frontend URL.
            new_password: New plain password selected by the user.

        Raises:
            AuthenticationError: If the recovery token is invalid, expired, or used.
            ValueError: If the new password does not satisfy the password policy.
        """

        token_hash = self._hash_opaque_token(raw_token.strip())
        user = self.repository.get_user_by_password_reset_token(token_hash)
        if user is None:
            raise AuthenticationError("Invalid or expired password reset link.")

        self._validate_new_password(new_password)
        if self.password_hasher.verify(new_password, user.password_hash):
            raise ValueError("New password must be different from the current password.")

        password_hash = self.password_hasher.hash(new_password)
        updated_user = self.repository.reset_password_with_token(token_hash, password_hash)
        if updated_user is None:
            raise AuthenticationError("Invalid or expired password reset link.")

    def _build_session(self, user: AuthUser, raw_refresh_token: str | None = None) -> AuthenticatedSession:
        """Create a response session from a user profile."""

        refresh_token = raw_refresh_token
        if refresh_token is None:
            refresh_token, refresh_hash, expires_at = self._new_refresh_token()
            self.repository.create_refresh_token(user.id, refresh_hash, expires_at)

        return AuthenticatedSession(
            access_token=self.token_service.create_access_token(user),
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=self.token_service.expires_in_seconds,
            refresh_expires_in=self.refresh_token_expire_days * 24 * 60 * 60,
            must_change_password=user.must_change_password,
            user=user,
        )

    def _new_refresh_token(self) -> tuple[str, str, datetime]:
        """Generate a raw refresh token, its hash, and expiration timestamp."""

        raw_token = secrets.token_urlsafe(48)
        token_hash = self._hash_refresh_token(raw_token)
        expires_at = datetime.now(UTC) + timedelta(days=self.refresh_token_expire_days)
        return raw_token, token_hash, expires_at

    def _hash_refresh_token(self, refresh_token: str) -> str:
        """Hash a raw refresh token for secure persistence."""

        return self._hash_opaque_token(refresh_token)

    def _hash_opaque_token(self, raw_token: str) -> str:
        """Hash a raw opaque token for secure persistence."""

        return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()

    def _build_password_reset_url(self, raw_token: str) -> str:
        """Append the raw recovery token to the configured frontend URL."""

        separator = "&" if "?" in self.frontend_reset_password_url else "?"
        return f"{self.frontend_reset_password_url}{separator}{urlencode({'token': raw_token})}"

    def _decode_token(self, token: str) -> dict[str, Any]:
        """Decode a JWT and convert library errors into authentication errors."""

        try:
            return self.token_service.decode_access_token(token)
        except jwt.PyJWTError as exc:
            raise AuthenticationError("Invalid or expired token.") from exc

    def _extract_user_id(self, claims: dict[str, Any]) -> int:
        """Read and validate the JWT subject claim."""

        subject = claims.get("sub")
        if subject is None:
            raise AuthenticationError("Invalid or expired token.")
        try:
            return int(subject)
        except (TypeError, ValueError) as exc:
            raise AuthenticationError("Invalid or expired token.") from exc

    def _validate_token_password_version(self, claims: dict[str, Any], user: AuthUser) -> None:
        """Reject tokens issued before the latest password change.

        Args:
            claims: Decoded JWT claims.
            user: Current database user.
        """

        if user.password_changed_at is None:
            if claims.get("pwd_changed_at") is not None:
                raise AuthenticationError("Invalid or expired token.")
            return
        token_password_version = claims.get("pwd_changed_at")
        current_password_version = user.password_changed_at.astimezone(UTC).isoformat()
        if token_password_version != current_password_version:
            raise AuthenticationError("Invalid or expired token.")

    def _validate_new_password(self, password: str) -> None:
        """Validate the new password strength.

        Args:
            password: New plain password.
        """

        if len(password) < 10:
            raise ValueError("New password must have at least 10 characters.")
        if len(password.encode("utf-8")) > 72:
            raise ValueError("New password must not exceed 72 bytes.")
        has_lower = any(character.islower() for character in password)
        has_upper = any(character.isupper() for character in password)
        has_digit = any(character.isdigit() for character in password)
        has_symbol = any(not character.isalnum() for character in password)
        if sum([has_lower, has_upper, has_digit, has_symbol]) < 3:
            raise ValueError(
                "New password must include at least three of: lowercase, uppercase, number, symbol."
            )
