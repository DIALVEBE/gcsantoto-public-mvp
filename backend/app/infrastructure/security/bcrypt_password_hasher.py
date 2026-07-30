"""Bcrypt password hasher implementation."""

import bcrypt


class BcryptPasswordHasher:
    """Hashes and verifies passwords with bcrypt."""

    def verify(self, plain_password: str, password_hash: str | None) -> bool:
        """Check whether a plain password matches a bcrypt hash.

        Args:
            plain_password: Password received from the user.
            password_hash: Stored bcrypt hash.

        Returns:
            bool: True when the password matches.
        """

        if not password_hash:
            return False
        try:
            return bcrypt.checkpw(
                plain_password.encode("utf-8"),
                password_hash.encode("utf-8"),
            )
        except ValueError:
            return False

    def hash(self, plain_password: str) -> str:
        """Hash a plain password with bcrypt.

        Args:
            plain_password: New password.

        Returns:
            str: Bcrypt hash ready to store in PostgreSQL.
        """

        hashed = bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt(rounds=12))
        return hashed.decode("utf-8")
