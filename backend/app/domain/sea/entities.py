"""Domain entities for SEA route follow-up."""

from dataclasses import dataclass, field
from datetime import date
from typing import Any


@dataclass(frozen=True)
class SeaMomentEntry:
    """One row from the official SEA moment sheets.

    Attributes:
        moment_type: SEA moment, either entry, permanence, or graduation.
        row_order: Row order inside the moment sheet.
        data: Flexible fields matching the official Excel columns.
    """

    moment_type: str
    row_order: int
    data: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class SeaImprovementAction:
    """One row from the SEA metaevaluation and improvement sheet.

    Attributes:
        moment_type: SEA moment that originated the finding.
        row_order: Row order inside the metaevaluation sheet.
        data: Flexible fields matching the official Excel columns.
    """

    moment_type: str
    row_order: int
    data: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class SeaReport:
    """SEA report header and nested official-format sections.

    Attributes:
        year: Academic year.
        period: Academic period numeric value.
        academic_period: Human-readable academic period, for example 2026-I.
        program_id: Program that owns the SEA report.
        study_plan_id: Curriculum plan whose entry profile guides the entry moment.
        responsible_user_id: User responsible for the SEA report.
        program_level: Pregrado or Posgrado.
        report_date: Report date.
        curriculum_committee_act_url: Institutional act link.
        sea_test_question_bank_id: Optional reusable question bank for SEA test creation.
        sea_test_survey_id: Optional published survey reused as SEA test.
        moment_entries: Official rows for entry, permanence, and graduation.
        improvement_actions: Metaevaluation and improvement actions.
    """

    year: int
    period: int
    academic_period: str
    program_id: int
    study_plan_id: int | None
    responsible_user_id: int | None
    program_level: str
    report_date: date
    curriculum_committee_act_url: str | None
    sea_test_question_bank_id: int | None
    sea_test_survey_id: int | None
    evaluation_observations: str | None
    meta_conclusions: str | None
    meta_observations: str | None
    moment_entries: list[SeaMomentEntry]
    improvement_actions: list[SeaImprovementAction]
