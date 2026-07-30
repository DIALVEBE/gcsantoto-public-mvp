"""Domain entities for Saber Pro follow-up."""

from dataclasses import dataclass


@dataclass(frozen=True)
class SaberProSkill:
    """Saber Pro skill or competency catalog item.

    Attributes:
        id: Skill identifier.
        name: Human-readable skill name.
        description: Skill description.
        test_type: Saber Pro test type, for example generic or specific.
    """

    id: int
    name: str
    description: str | None
    test_type: str


@dataclass(frozen=True)
class SaberProRecord:
    """Saber Pro strategy record entered by a teacher for a group.

    Attributes:
        year: Academic year.
        period: Academic period or semester.
        program_id: Legacy program identifier. New records are tied to a group.
        group_id: Group where the strategy was applied.
        description: Strategy description entered by the teacher.
        skill_id: Optional Saber Pro skill linked to the strategy.
        implemented: Whether the academic space implemented Saber Pro work.
        competences: Competences addressed by the record.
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
    description: str
    skill_id: int | None
    implemented: bool
    competences: str | None
    support_resource: str | None
    high_result: int
    medium_result: int
    low_result: int
    evidence: str
