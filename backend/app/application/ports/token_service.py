"""JWT token service port used by authentication use cases."""

from typing import Any, Protocol

from app.domain.auth.entities import AuthUser


class TokenService(Protocol):
    """Contract for access-token creation and decoding."""

    @property
    def expires_in_seconds(self) -> int:
        """Return configured access-token lifetime in seconds."""

    def create_access_token(self, user: AuthUser) -> str:
        """Create a signed access token for a user.

        Args:
            user: Authenticated user.

        Returns:
            str: Signed JWT.
        """

    def decode_access_token(self, token: str) -> dict[str, Any]:
        """Decode and validate a signed access token.

        Args:
            token: Bearer token without the `Bearer` prefix.

        Returns:
            dict[str, Any]: Token claims.
        """
