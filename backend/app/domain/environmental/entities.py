"""Domain entities for environmental dimension follow-up."""

from dataclasses import dataclass


@dataclass(frozen=True)
class EnvironmentalRecord:
    """Environmental strategy results entered by a teacher for a group.

    Attributes:
        year: Academic year.
        period: Academic period or semester.
        group_id: Group where the strategy was applied.
        strategy: Environmental strategy description.
        sdg_ids: Sustainable Development Goal identifiers.
        description: Qualitative activity description used by institutional reports.
        obtained_results: Qualitative results obtained in the activity.
        support_resource: Evidence link or support resource label.
        high_result: Percentage of high results.
        medium_result: Percentage of medium results.
        low_result: Percentage of low results.
        evidence: Text summary or first uploaded evidence filename.
    """

    year: int
    period: int
    group_id: int
    strategy: str
    sdg_ids: list[int]
    description: str | None
    obtained_results: str | None
    support_resource: str | None
    high_result: int
    medium_result: int
    low_result: int
    evidence: str


@dataclass(frozen=True)
class StoredEvidence:
    """Metadata for a file persisted by the storage adapter.

    Attributes:
        original_filename: Name received from the upload request.
        stored_filename: Safe filename used on disk.
        storage_path: Relative or absolute path persisted in the database.
        content_type: MIME type reported by the client.
        file_size: Size in bytes.
    """

    original_filename: str
    stored_filename: str
    storage_path: str
    content_type: str | None
    file_size: int
