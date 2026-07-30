"""Domain entities for the syllabus follow-up module."""

from dataclasses import dataclass, field
from datetime import date
from typing import Literal


QuestionType = Literal["yes_no", "true_false", "single_choice", "multiple_choice"]
BankScope = Literal["global", "program"]


@dataclass(frozen=True)
class AnswerOption:
    """Selectable answer option for a survey question.

    Attributes:
        label: Human readable option shown to the user.
        value: Stable value stored in survey answers and used for aggregation.
        display_order: Position used when rendering the option.
    """

    label: str
    value: str
    display_order: int


@dataclass(frozen=True)
class BankQuestion:
    """Question definition inside a reusable syllabus question bank.

    Attributes:
        description: Text of the question.
        question_type: Supported question type.
        single_answer: Whether the student can select only one option.
        display_order: Position inside the category.
        options: Selectable answer options.
    """

    description: str
    question_type: QuestionType
    single_answer: bool
    display_order: int
    options: list[AnswerOption] = field(default_factory=list)


@dataclass(frozen=True)
class BankCategory:
    """Question category or aspect inside a bank.

    Attributes:
        name: Category name used for filtering and dashboards.
        display_order: Position inside the question bank.
        questions: Reusable questions that belong to the category.
    """

    name: str
    display_order: int
    questions: list[BankQuestion] = field(default_factory=list)


@dataclass(frozen=True)
class QuestionBank:
    """Reusable set of questions created by a curriculum leader.

    Attributes:
        name: Question bank name.
        description: Optional bank description.
        bank_scope: Whether the bank is global or owned by one program.
        program_id: Program that owns the bank. It is empty for global banks.
        creator_id: User who created the bank.
        survey_module: Functional module that owns the bank workflow.
        categories: Categories and questions included in the bank.
    """

    name: str
    description: str | None
    bank_scope: BankScope
    program_id: int | None
    creator_id: int
    categories: list[BankCategory]
    survey_module: str = "syllabus"


@dataclass(frozen=True)
class SurveyPublication:
    """Data required to publish a syllabus survey from a question bank.

    Attributes:
        question_bank_id: Source bank copied into the survey.
        program_id: Program that will use the survey.
        title: Survey title shown to students and reports.
        welcome: Optional welcome text shown before answering.
        year: Academic year.
        period: Academic period or semester.
        start_date: Date when the survey becomes available.
        end_date: Date when the survey closes.
        creator_id: User who publishes the survey.
        survey_module: Functional module that owns the published assessment.
    """

    question_bank_id: int
    program_id: int
    title: str
    welcome: str | None
    year: int
    period: int
    start_date: date
    end_date: date
    creator_id: int
    survey_module: str = "syllabus"
