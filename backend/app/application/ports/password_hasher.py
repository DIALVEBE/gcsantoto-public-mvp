"""Password hashing port used by authentication use cases."""

from typing import Protocol


class PasswordHasher(Protocol):
    """Contract for secure password hashing and verification."""

    def verify(self, plain_password: str, password_hash: str | None) -> bool:
        """Check whether a plain password matches a stored hash.

        Args:
            plain_password: Password received from the user.
            password_hash: Stored password hash.

        Returns:
            bool: True when the password matches.
        """

    def hash(self, plain_password: str) -> str:
        """Hash a plain password for storage.

        Args:
            plain_password: New password.

        Returns:
            str: Secure password hash.
        """
