"""Domain entities for pedagogical and didactic strategy follow-up."""

from dataclasses import dataclass


@dataclass(frozen=True)
class PedagogicalStrategy:
    """Institutional strategy catalog item.

    Attributes:
        id: Strategy identifier.
        code: Stable technical code used by integrations and seed data.
        name: Human-readable strategy name.
        description: Detailed explanation shown before teacher selection.
        theoretical_basis: Short academic rationale for the strategy.
        typical_evidence: Suggested evidence files or artifacts.
        requires_custom_detail: Whether the teacher must explain a custom strategy.
    """

    id: int
    code: str
    name: str
    description: str
    theoretical_basis: str | None
    typical_evidence: str | None
    requires_custom_detail: bool


@dataclass(frozen=True)
class PedagogicalRecord:
    """Pedagogical strategy application entered by a teacher for a group.

    Attributes:
        year: Academic year.
        period: Academic period or semester.
        group_id: Group where the strategy was applied.
        strategy_ids: Selected institutional strategy identifiers.
        other_strategy_detail: Required explanation when the selected strategy is `Other`.
        goal: Objective pursued with the strategy.
        description: Description of how the strategy was applied.
        population: Number of students or participants reached.
        obtained_results: Qualitative results obtained with the strategy.
        support_resource: Evidence link or support resource label.
        high_result: Percentage of high results.
        medium_result: Percentage of medium results.
        low_result: Percentage of low results.
        evidence: Text summary or first uploaded evidence filename.
    """

    year: int
    period: int
    group_id: int
    strategy_ids: list[int]
    other_strategy_detail: str | None
    goal: str
    description: str
    population: int
    obtained_results: str | None
    support_resource: str | None
    high_result: int
    medium_result: int
    low_result: int
    evidence: str


@dataclass(frozen=True)
class ClassroomProject:
    """Classroom project reported for a group.

    Attributes:
        year: Academic year.
        period: Academic period or semester.
        group_id: Group where the classroom project was implemented.
        project: Project name or short description.
        implementation: How the classroom project was implemented.
        high_result: Percentage of high results.
        medium_result: Percentage of medium results.
        low_result: Percentage of low results.
        evidence: Text evidence, URL, or first uploaded evidence filename.
    """

    year: int
    period: int
    group_id: int
    project: str
    implementation: str
    high_result: int
    medium_result: int
    low_result: int
    evidence: str
