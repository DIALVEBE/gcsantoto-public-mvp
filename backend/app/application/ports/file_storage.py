"""File storage port used by modules that receive uploads."""

from typing import BinaryIO, Protocol

from app.domain.environmental.entities import StoredEvidence


class FileStorage(Protocol):
    """Contract for saving uploaded files outside the database."""

    def save(
        self,
        owner_type: str,
        owner_id: int,
        filename: str,
        content_type: str | None,
        stream: BinaryIO,
    ) -> StoredEvidence:
        """Persist a file stream.

        Args:
            owner_type: Module owner type, for example `environmental`.
            owner_id: Identifier of the module record.
            filename: Original filename received from the client.
            content_type: MIME type reported by the client.
            stream: Binary file stream to persist.

        Returns:
            StoredEvidence: Metadata describing the stored file.
        """

