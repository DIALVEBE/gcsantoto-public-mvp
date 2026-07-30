"""Local filesystem storage adapter for uploaded evidence files."""

from pathlib import Path
from typing import BinaryIO
from uuid import uuid4

from app.domain.environmental.entities import StoredEvidence


class LocalFileStorage:
    """Stores uploaded files on the local filesystem.

    Args:
        base_path: Base folder where uploaded files will be stored.
    """

    def __init__(self, base_path: str, max_file_size_bytes: int | None = None) -> None:
        self.base_path = Path(base_path)
        self.max_file_size_bytes = max_file_size_bytes

    def save(
        self,
        owner_type: str,
        owner_id: int,
        filename: str,
        content_type: str | None,
        stream: BinaryIO,
    ) -> StoredEvidence:
        """Persist a file stream in a module-specific folder.

        Args:
            owner_type: Module owner type.
            owner_id: Identifier of the owner record.
            filename: Original filename.
            content_type: MIME type.
            stream: Binary file stream.

        Returns:
            StoredEvidence: Metadata for the stored file.
        """

        safe_name = Path(filename).name or "evidence.bin"
        stored_filename = f"{uuid4().hex}_{safe_name}"
        target_dir = self.base_path / owner_type / str(owner_id)
        target_dir.mkdir(parents=True, exist_ok=True)
        target_path = target_dir / stored_filename

        size = 0
        with target_path.open("wb") as output:
            while chunk := stream.read(1024 * 1024):
                size += len(chunk)
                if self.max_file_size_bytes is not None and size > self.max_file_size_bytes:
                    output.close()
                    target_path.unlink(missing_ok=True)
                    max_mb = self.max_file_size_bytes // (1024 * 1024)
                    raise ValueError(f"El archivo supera el tamaño máximo permitido de {max_mb} MB.")
                output.write(chunk)

        return StoredEvidence(
            original_filename=safe_name,
            stored_filename=stored_filename,
            storage_path=str(target_path),
            content_type=content_type,
            file_size=size,
        )
