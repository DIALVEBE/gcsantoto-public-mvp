"""Outbound email port used by application workflows."""

from typing import Protocol


class EmailSender(Protocol):
    """Contract for transactional email delivery."""

    def send_password_reset(
        self,
        recipient_email: str,
        recipient_name: str,
        reset_url: str,
        expires_in_minutes: int,
    ) -> None:
        """Send a password recovery link.

        Args:
            recipient_email: Destination email address.
            recipient_name: Destination user's display name.
            reset_url: One-time frontend URL containing the raw recovery token.
            expires_in_minutes: Number of minutes before the link expires.
        """

    def send_notification(
        self,
        recipient_email: str,
        recipient_name: str,
        subject: str,
        body: str,
    ) -> None:
        """Send a plain-text notification message.

        Args:
            recipient_email: Intended destination email address.
            recipient_name: Destination user's display name.
            subject: Message subject.
            body: Plain-text body.
        """
