"""Domain entities for entrepreneurship and innovation follow-up."""

from dataclasses import dataclass


@dataclass(frozen=True)
class InnovationRecord:
    """Entrepreneurship or innovation initiative entered by a teacher for a group.

    Attributes:
        year: Academic year.
        period: Academic period or semester.
        program_id: Legacy program identifier. New records are tied to a group.
        group_id: Group where the initiative was applied.
        implemented: Whether the academic space implemented entrepreneurship or innovation work.
        strategy: Short initiative or strategy name.
        description: Detailed initiative description.
        high_result: Percentage of high results.
        medium_result: Percentage of medium results.
        low_result: Percentage of low results.
        evidence: Text summary or first uploaded evidence filename.
    """

    year: int
    period: int
    program_id: int | None
    group_id: int
    implemented: bool
    strategy: str
    description: str
    high_result: int
    medium_result: int
    low_result: int
    evidence: str
