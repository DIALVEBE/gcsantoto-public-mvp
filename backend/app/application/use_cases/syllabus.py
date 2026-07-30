"""Use cases for the syllabus follow-up module."""

from datetime import date
from re import sub
from unicodedata import combining, normalize
from typing import Any

from app.application.ports.report_generator import SyllabusReportGenerator
from app.application.ports.syllabus_repository import SyllabusRepository
from app.application.use_cases.report_download import ReportDownload, build_report_download
from app.domain.syllabus.entities import (
    AnswerOption,
    BankCategory,
    BankQuestion,
    QuestionBank,
    SurveyPublication,
)

SYLLABUS_ALLOWED_BANK_CATEGORIES = {
    "socializacion y claridad del syllabus",
    "contenidos del syllabus",
    "pertinencia tematica del syllabus",
    "actividades de aprendizaje previstas en el syllabus",
    "evaluacion definida en el syllabus",
    "recursos y materiales del syllabus",
}


class SyllabusUseCases:
    """Coordinates syllabus module workflows without depending on FastAPI or SQL.

    Args:
        repository: Persistence port used to read and write syllabus data.
        report_generator: Report port used to render Word files.
    """

    def __init__(
        self,
        repository: SyllabusRepository,
        report_generator: SyllabusReportGenerator,
    ) -> None:
        self.repository = repository
        self.report_generator = report_generator

    def create_question_bank(self, data: dict[str, Any]) -> int:
        """Create a reusable question bank for syllabus surveys.

        Args:
            data: Request payload with bank metadata, categories, questions, and options.

        Returns:
            int: Identifier of the created question bank.
        """

        categories = [
            BankCategory(
                name=category["name"],
                display_order=category.get("display_order") or index + 1,
                questions=[
                    self._build_bank_question(question, question_index + 1)
                    for question_index, question in enumerate(category.get("questions", []))
                ],
            )
            for index, category in enumerate(data.get("categories", []))
        ]

        if not categories:
            raise ValueError("A question bank must include at least one category.")
        survey_module = data.get("survey_module", "syllabus")
        if survey_module == "syllabus" and any(
            _normalize_syllabus_category(category.name) not in SYLLABUS_ALLOWED_BANK_CATEGORIES
            for category in categories
        ):
            raise ValueError(
                "Question bank categories must evaluate the syllabus, its contents, and thematic relevance."
            )

        bank = QuestionBank(
            name=data["name"],
            description=data.get("description"),
            bank_scope=data.get("bank_scope", "global"),
            program_id=data.get("program_id"),
            creator_id=data["creator_id"],
            categories=categories,
            survey_module=survey_module,
        )
        return self.repository.create_question_bank(bank)

    def publish_survey(self, data: dict[str, Any]) -> int:
        """Publish a survey by copying a question bank into a period.

        Args:
            data: Request payload with survey publication data.

        Returns:
            int: Identifier of the created survey.
        """

        start_date = data["start_date"]
        end_date = data["end_date"]
        if isinstance(start_date, str):
            start_date = date.fromisoformat(start_date)
        if isinstance(end_date, str):
            end_date = date.fromisoformat(end_date)
        if end_date < start_date:
            raise ValueError("Survey end date must be greater than or equal to start date.")

        publication = SurveyPublication(
            question_bank_id=data["question_bank_id"],
            program_id=data["program_id"],
            title=data["title"],
            welcome=data.get("welcome"),
            year=data["year"],
            period=data["period"],
            start_date=start_date,
            end_date=end_date,
            creator_id=data["creator_id"],
            survey_module=data.get("survey_module", "syllabus"),
        )
        return self.repository.publish_survey_from_bank(publication)

    def list_question_banks(
        self,
        program_id: int | None = None,
        include_global: bool = True,
    ) -> list[dict[str, Any]]:
        """List question banks available for reuse.

        Args:
            program_id: Optional program filter.
            include_global: Whether global banks should be returned.

        Returns:
            list[dict[str, Any]]: Question bank summaries.
        """

        return self.repository.list_question_banks(
            program_id=program_id,
            include_global=include_global,
        )

    def update_question_bank(self, bank_id: int, data: dict[str, Any], actor_id: int) -> int:
        """Update safe question bank metadata without altering published questions.

        Args:
            bank_id: Question bank identifier.
            data: Editable bank metadata.
            actor_id: User performing the update.

        Returns:
            int: Updated bank identifier.
        """

        name = str(data.get("name") or "").strip()
        if not name:
            raise ValueError("Question bank name cannot be empty.")
        return self.repository.update_question_bank(
            bank_id,
            {"name": name, "description": data.get("description")},
            actor_id,
        )

    def delete_question_bank(self, bank_id: int, actor_id: int) -> int:
        """Deactivate a question bank while preserving historical surveys.

        Args:
            bank_id: Question bank identifier.
            actor_id: User performing the deletion.

        Returns:
            int: Deleted bank identifier.
        """

        return self.repository.delete_question_bank(bank_id, actor_id)

    def select_program_question_bank(
        self,
        program_id: int,
        question_bank_id: int,
        selected_by_user_id: int,
    ) -> int:
        """Select the active question bank used by a program.

        Args:
            program_id: Program identifier.
            question_bank_id: Question bank identifier.
            selected_by_user_id: User who selects the bank.

        Returns:
            int: Selection identifier.
        """

        return self.repository.select_program_question_bank(
            program_id=program_id,
            question_bank_id=question_bank_id,
            selected_by_user_id=selected_by_user_id,
        )

    def list_surveys(self, program_id: int | None = None, survey_module: str = "syllabus") -> list[dict[str, Any]]:
        """List surveys, optionally filtered by program.

        Args:
            program_id: Optional program identifier.

        Returns:
            list[dict[str, Any]]: Survey summaries.
        """

        return self.repository.list_surveys(program_id=program_id, survey_module=survey_module)

    def update_survey(self, survey_id: int, data: dict[str, Any], actor_id: int, survey_module: str = "syllabus") -> int:
        """Update survey metadata that does not alter already copied questions.

        Args:
            survey_id: Survey identifier.
            data: Editable survey metadata from the API.
            actor_id: User performing the update.
            survey_module: Functional module that owns the survey.

        Returns:
            int: Updated survey identifier.
        """

        update_data = dict(data)
        start_date = update_data.get("start_date")
        end_date = update_data.get("end_date")
        if isinstance(start_date, str):
            start_date = date.fromisoformat(start_date)
            update_data["start_date"] = start_date
        if isinstance(end_date, str):
            end_date = date.fromisoformat(end_date)
            update_data["end_date"] = end_date
        if start_date and end_date and end_date < start_date:
            raise ValueError("Survey end date must be greater than or equal to start date.")
        if update_data.get("title") is not None and not str(update_data["title"]).strip():
            raise ValueError("Survey title cannot be empty.")
        return self.repository.update_survey(survey_id, update_data, actor_id, survey_module)

    def unpublish_survey(self, survey_id: int, actor_id: int, survey_module: str = "syllabus") -> int:
        """Close a published survey so students no longer receive it.

        Args:
            survey_id: Survey identifier.
            actor_id: User performing the update.
            survey_module: Functional module that owns the survey.

        Returns:
            int: Closed survey identifier.
        """

        return self.repository.unpublish_survey(survey_id, actor_id, survey_module)

    def list_student_surveys(self, student_email: str, survey_module: str = "syllabus") -> list[dict[str, Any]]:
        """List published surveys available to a student.

        Args:
            student_email: Authenticated student institutional email.

        Returns:
            list[dict[str, Any]]: Published survey summaries for the student's programs.
        """

        return self.repository.list_student_surveys(student_email=student_email, survey_module=survey_module)

    def get_student_survey(self, survey_id: int, student_email: str, survey_module: str = "syllabus") -> dict[str, Any]:
        """Return a published survey with the student's eligible groups.

        Args:
            survey_id: Survey identifier.
            student_email: Student email.

        Returns:
            dict[str, Any]: Survey payload ready for a student UI.
        """

        return self.repository.get_student_survey(survey_id, student_email, survey_module)

    def submit_student_answers(
        self,
        survey_id: int,
        group_id: int,
        student_email: str,
        answers: list[dict[str, Any]],
        submission_key: str,
        survey_module: str = "syllabus",
    ) -> int:
        """Submit student answers for a group.

        Args:
            survey_id: Survey identifier.
            group_id: Group identifier.
            student_email: Student email.
            answers: List of question answers.

        Returns:
            int: Number of stored answer rows.
        """

        if not answers:
            raise ValueError("At least one answer is required.")
        return self.repository.submit_student_answers(
            survey_id=survey_id,
            group_id=group_id,
            student_email=student_email,
            answers=answers,
            submission_key=submission_key,
            survey_module=survey_module,
        )

    def request_attempt_reopening(
        self, survey_id: int, group_id: int, student_email: str, reason: str,
        survey_module: str = "syllabus"
    ) -> int:
        """Create a pending reopening request for the student's submitted attempt."""

        return self.repository.request_attempt_reopening(
            survey_id, group_id, student_email, reason.strip(), survey_module
        )

    def list_attempt_roster(self, survey_id: int, group_id: int, responsible_user_id: int) -> list[dict[str, Any]]:
        """Return enrollment and attempt states after validating responsible-user scope."""

        return self.repository.list_attempt_roster(survey_id, group_id, responsible_user_id)

    def decide_reopening_request(
        self, request_id: int, decision: str, note: str | None, responsible_user_id: int
    ) -> int:
        """Approve or reject a pending reopening request."""

        if decision not in {"approved", "rejected"}:
            raise ValueError("Decision must be approved or rejected.")
        return self.repository.decide_reopening_request(request_id, decision, note, responsible_user_id)

    def reopen_student_survey_attempt(
        self,
        survey_id: int,
        group_id: int,
        student_email: str,
        reopened_by_user_id: int,
    ) -> int:
        """Reopen one student's survey attempt through a support action.

        Args:
            survey_id: Survey identifier.
            group_id: Group identifier.
            student_email: Student email.
            reopened_by_user_id: User performing the support action.

        Returns:
            int: Number of active answer rows reopened.
        """

        return self.repository.reopen_student_survey_attempt(
            survey_id=survey_id,
            group_id=group_id,
            student_email=student_email,
            reopened_by_user_id=reopened_by_user_id,
        )

    def save_group_analysis(
        self,
        survey_id: int,
        group_id: int,
        analysis: str,
        student_comments: str | None,
    ) -> int:
        """Save qualitative analysis for report generation.

        Args:
            survey_id: Survey identifier.
            group_id: Group identifier.
            analysis: Qualitative analysis text.
            student_comments: Optional student comments.

        Returns:
            int: Identifier of the saved analysis row.
        """

        if not analysis.strip():
            raise ValueError("Analysis cannot be empty.")
        return self.repository.save_group_analysis(
            survey_id=survey_id,
            group_id=group_id,
            analysis=analysis,
            student_comments=student_comments,
        )

    def upsert_weekly_tracking(self, data: dict[str, Any]) -> int:
        """Create or update one weekly syllabus tracking row.

        Args:
            data: Weekly tracking payload from the API.

        Returns:
            int: Tracking row identifier.
        """

        week_number = data["week_number"]
        week_end_number = data.get("week_end_number") or week_number
        compliance = data.get("compliance_percentage", 0)
        if week_number < 1 or week_number > 24:
            raise ValueError("Week number must be between 1 and 24.")
        if week_end_number < 1 or week_end_number > 24:
            raise ValueError("Week end number must be between 1 and 24.")
        if week_end_number < week_number:
            raise ValueError("Week end number must be greater than or equal to week number.")
        if compliance < 0 or compliance > 100:
            raise ValueError("Compliance percentage must be between 0 and 100.")
        data["week_end_number"] = week_end_number
        return self.repository.upsert_weekly_tracking(data)

    def upsert_subject_qualitative(self, data: dict[str, Any]) -> int:
        """Create or update subject-level syllabus SWOT analysis."""

        if not any(
            (data.get("strengths"), data.get("weaknesses"), data.get("opportunities"), data.get("threats"))
        ):
            raise ValueError("At least one qualitative field is required.")
        return self.repository.upsert_subject_qualitative(data)

    def upsert_structural_observation(self, data: dict[str, Any]) -> int:
        """Create or update a syllabus structural observation."""

        return self.repository.upsert_structural_observation(data)

    def get_tracking_report(self, filters: dict[str, Any]) -> dict[str, Any]:
        """Return syllabus bitacora data for institutional reports."""

        return self.repository.get_tracking_report(filters)

    def get_dashboard(self, filters: dict[str, Any]) -> dict[str, Any]:
        """Return dashboard aggregates for the syllabus module.

        Args:
            filters: Optional organizational and academic filter values.

        Returns:
            dict[str, Any]: KPI and stacked-bar data.
        """

        return self.repository.get_dashboard(filters)

    def build_report(self, filters: dict[str, Any]) -> bytes:
        """Build a Word report using the same data as the dashboard.

        Args:
            filters: Optional organizational and academic filter values.

        Returns:
            bytes: DOCX file content.
        """

        dashboard = self.repository.get_dashboard(filters)
        return self.report_generator.build_word_report(dashboard)

    def build_report_with_filename(self, filters: dict[str, Any]) -> tuple[bytes, str]:
        """Build a Word report and a meaningful download filename.

        Args:
            filters: Optional organizational and academic filter values.

        Returns:
            tuple[bytes, str]: DOCX file content and suggested filename.
        """

        dashboard = self.repository.get_dashboard(filters)
        return self.report_generator.build_word_report(dashboard), _build_report_filename(dashboard)

    def build_report_download(self, filters: dict[str, Any], include_attachments: bool) -> ReportDownload:
        """Build a report download with optional evidence attachments.

        Args:
            filters: Optional organizational and academic filter values.
            include_attachments: Whether evidence files should be packaged.

        Returns:
            ReportDownload: Download bytes, filename, and media type.
        """

        dashboard = self.repository.get_dashboard(filters)
        filename = _build_report_filename(dashboard)
        report_content = self.report_generator.build_word_report(dashboard)
        return build_report_download(report_content, filename, dashboard, include_attachments)

    def get_filter_options(self, filters: dict[str, Any] | None = None) -> dict[str, Any]:
        """Return filter options for dashboards and reports.

        Returns:
            dict[str, Any]: Available filters.
        """

        return self.repository.get_filter_options(filters)

    def _build_bank_question(self, data: dict[str, Any], display_order: int) -> BankQuestion:
        """Build and validate a bank question.

        Args:
            data: Question payload.
            display_order: Default display order if the payload omits one.

        Returns:
            BankQuestion: Validated domain question.
        """

        question_type = data["question_type"]
        options = data.get("options") or self._default_options(question_type)
        single_answer = data.get("single_answer")
        if single_answer is None:
            single_answer = question_type != "multiple_choice"

        if question_type == "multiple_choice" and single_answer:
            raise ValueError("Multiple choice questions cannot be marked as single answer.")
        if not options:
            raise ValueError("Questions must include answer options.")

        return BankQuestion(
            description=data["description"],
            question_type=question_type,
            single_answer=single_answer,
            display_order=data.get("display_order") or display_order,
            options=[
                AnswerOption(
                    label=option["label"],
                    value=option.get("value") or option["label"],
                    display_order=option.get("display_order") or option_index + 1,
                )
                for option_index, option in enumerate(options)
            ],
        )

    def _default_options(self, question_type: str) -> list[dict[str, Any]]:
        """Return default options for binary question types.

        Args:
            question_type: Question type from the request payload.

        Returns:
            list[dict[str, Any]]: Default options or an empty list.
        """

        if question_type == "yes_no":
            return [{"label": "Sí", "value": "Sí"}, {"label": "No", "value": "No"}]
        if question_type == "true_false":
            return [
                {"label": "Verdadero", "value": "Verdadero"},
                {"label": "Falso", "value": "Falso"},
            ]
        return []


def _build_report_filename(dashboard: dict[str, Any]) -> str:
    """Build a meaningful Syllabus report filename.

    Args:
        dashboard: Dashboard data used to generate the report.

    Returns:
        str: Safe DOCX filename.
    """

    context = dashboard.get("report_context", {})
    filters = dashboard.get("filters", {})
    parts = ["informe", "seguimiento", "syllabus"]
    program_name = context.get("program_name")
    if program_name:
        parts.append(str(program_name))
    elif filters.get("program_id"):
        parts.append(f"programa-{filters['program_id']}")
    if filters.get("survey_id"):
        parts.append(f"encuesta-{filters['survey_id']}")
    year = context.get("year") or filters.get("year")
    period = context.get("period") or filters.get("period")
    if year and period:
        parts.append(f"{year}-{period}")
    elif year:
        parts.append(str(year))
    return f"{_slugify_filename('-'.join(parts))}.docx"


def _slugify_filename(value: str) -> str:
    """Convert text into a filesystem and HTTP-header friendly slug.

    Args:
        value: Text to normalize.

    Returns:
        str: Lowercase ASCII slug.
    """

    normalized = normalize("NFKD", value)
    ascii_text = "".join(character for character in normalized if not combining(character))
    slug = sub(r"[^A-Za-z0-9]+", "-", ascii_text).strip("-").lower()
    return slug or "informe-seguimiento-syllabus"


def _normalize_syllabus_category(value: str) -> str:
    """Normalize category labels for Syllabus bank allow-list checks."""

    normalized = normalize("NFKD", value)
    without_marks = "".join(character for character in normalized if not combining(character))
    return sub(r"\s+", " ", without_marks.casefold()).strip()
