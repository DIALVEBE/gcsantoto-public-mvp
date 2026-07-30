"""JWT access-token service implementation."""

from datetime import UTC, datetime, timedelta
from typing import Any

import jwt

from app.domain.auth.entities import AuthUser


class JwtTokenService:
    """Creates and validates signed JWT access tokens."""

    def __init__(
        self,
        secret_key: str,
        algorithm: str,
        access_token_expire_minutes: int,
    ) -> None:
        self.secret_key = secret_key
        self.algorithm = algorithm
        self.access_token_expire_minutes = access_token_expire_minutes

    @property
    def expires_in_seconds(self) -> int:
        """Return configured access-token lifetime in seconds."""

        return self.access_token_expire_minutes * 60

    def create_access_token(self, user: AuthUser) -> str:
        """Create a signed access token for a user.

        Args:
            user: Authenticated user.

        Returns:
            str: Signed JWT.
        """

        now = datetime.now(UTC)
        expires_at = now + timedelta(minutes=self.access_token_expire_minutes)
        payload = {
            "sub": str(user.id),
            "email": user.email,
            "iat": int(now.timestamp()),
            "exp": int(expires_at.timestamp()),
            "pwd_changed_at": (
                user.password_changed_at.astimezone(UTC).isoformat()
                if user.password_changed_at
                else None
            ),
        }
        return jwt.encode(payload, self.secret_key, algorithm=self.algorithm)

    def decode_access_token(self, token: str) -> dict[str, Any]:
        """Decode and validate a signed access token.

        Args:
            token: Bearer token without the `Bearer` prefix.

        Returns:
            dict[str, Any]: Token claims.
        """

        return jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
