"""Domain entities for curriculum internationalization follow-up."""

from dataclasses import dataclass


@dataclass(frozen=True)
class InternationalizationCategory:
    """Curriculum internationalization category catalog item.

    Attributes:
        id: Category identifier.
        code: Stable technical code used by integrations and seed data.
        name: Human-readable category name.
        description: Detailed explanation shown before teacher selection.
        typical_evidence: Suggested evidence files or artifacts.
    """

    id: int
    code: str
    name: str
    description: str
    typical_evidence: str | None


@dataclass(frozen=True)
class InternationalizationRecord:
    """Internationalization record entered by a teacher for a group.

    Attributes:
        year: Academic year.
        period: Academic period or semester.
        program_id: Legacy program identifier. New records are tied to a group.
        group_id: Group where the category was applied.
        category_ids: Selected internationalization category identifiers.
        description: Description of what was implemented.
        obtained_results: Qualitative results obtained in the activity.
        support_resource: Evidence link or support resource label.
        high_result: Percentage of high results.
        medium_result: Percentage of medium results.
        low_result: Percentage of low results.
        evidence: Text summary or first uploaded evidence filename.
    """

    year: int
    period: int
    program_id: int | None
    group_id: int
    category_ids: list[int]
    description: str
    obtained_results: str | None
    support_resource: str | None
    high_result: int
    medium_result: int
    low_result: int
    evidence: str
