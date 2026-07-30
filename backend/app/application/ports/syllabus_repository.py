"""Repository port required by syllabus use cases."""

from typing import Any, Protocol

from app.domain.syllabus.entities import QuestionBank, SurveyPublication


class SyllabusRepository(Protocol):
    """Persistence contract for the syllabus module.

    Implementations can use PostgreSQL, in-memory data, or another storage
    system without changing the application use cases.
    """

    def create_question_bank(self, bank: QuestionBank) -> int:
        """Persist a reusable question bank.

        Args:
            bank: Question bank with categories, questions, and options.

        Returns:
            int: Identifier of the created question bank.
        """

    def publish_survey_from_bank(self, publication: SurveyPublication) -> int:
        """Publish a survey by copying questions from a bank.

        Args:
            publication: Publication metadata and source bank ID.

        Returns:
            int: Identifier of the created survey.
        """

    def list_question_banks(
        self,
        program_id: int | None = None,
        include_global: bool = True,
    ) -> list[dict[str, Any]]:
        """Return question banks available to a program or globally.

        Args:
            program_id: Optional program that needs available banks.
            include_global: Whether global banks should be included.

        Returns:
            list[dict[str, Any]]: Available question bank summaries.
        """

    def update_question_bank(self, bank_id: int, data: dict[str, Any], actor_id: int) -> int:
        """Update editable metadata for a reusable question bank.

        Args:
            bank_id: Question bank identifier.
            data: Editable bank metadata.
            actor_id: User performing the update.

        Returns:
            int: Updated bank identifier.
        """

    def delete_question_bank(self, bank_id: int, actor_id: int) -> int:
        """Soft-delete a reusable question bank and remove active selections.

        Args:
            bank_id: Question bank identifier.
            actor_id: User performing the deletion.

        Returns:
            int: Deleted bank identifier.
        """

    def select_program_question_bank(
        self,
        program_id: int,
        question_bank_id: int,
        selected_by_user_id: int,
    ) -> int:
        """Set the active question bank selected by a program.

        Args:
            program_id: Program that will use the bank.
            question_bank_id: Bank selected for the program.
            selected_by_user_id: User performing the selection.

        Returns:
            int: Selection row identifier.
        """

    def list_surveys(self, program_id: int | None = None, survey_module: str = "syllabus") -> list[dict[str, Any]]:
        """Return published or draft surveys.

        Args:
            program_id: Optional program filter.

        Returns:
            list[dict[str, Any]]: Survey summaries.
        """

    def update_survey(self, survey_id: int, data: dict[str, Any], actor_id: int, survey_module: str = "syllabus") -> int:
        """Update survey publication metadata without changing copied questions.

        Args:
            survey_id: Survey identifier.
            data: Editable survey fields.
            actor_id: User performing the update.
            survey_module: Functional module that owns the survey.

        Returns:
            int: Updated survey identifier.
        """

    def unpublish_survey(self, survey_id: int, actor_id: int, survey_module: str = "syllabus") -> int:
        """Close a survey so students no longer see it as answerable.

        Args:
            survey_id: Survey identifier.
            actor_id: User performing the status change.
            survey_module: Functional module that owns the survey.

        Returns:
            int: Closed survey identifier.
        """

    def list_student_surveys(self, student_email: str, survey_module: str = "syllabus") -> list[dict[str, Any]]:
        """Return published surveys available to one student.

        Args:
            student_email: Student email used to locate enrollments.

        Returns:
            list[dict[str, Any]]: Survey summaries linked to the student's programs.
        """

    def get_student_survey(self, survey_id: int, student_email: str, survey_module: str = "syllabus") -> dict[str, Any]:
        """Return a survey prepared for a student.

        Args:
            survey_id: Survey identifier.
            student_email: Student email used to locate enrollment.

        Returns:
            dict[str, Any]: Survey, categories, questions, options, and groups.
        """

    def submit_student_answers(
        self,
        survey_id: int,
        group_id: int,
        student_email: str,
        answers: list[dict[str, Any]],
        submission_key: str,
        survey_module: str = "syllabus",
    ) -> int:
        """Persist student answers for a group and survey.

        Args:
            survey_id: Survey being answered.
            group_id: Group being evaluated.
            student_email: Email of the student submitting answers.
            answers: Submitted answers grouped by question.

        Returns:
            int: Number of answer rows inserted.
        """

    def request_attempt_reopening(self, survey_id: int, group_id: int, student_email: str, reason: str, survey_module: str = "syllabus") -> int: ...
    def list_attempt_roster(self, survey_id: int, group_id: int, responsible_user_id: int) -> list[dict[str, Any]]: ...
    def decide_reopening_request(self, request_id: int, decision: str, note: str | None, responsible_user_id: int) -> int: ...

    def reopen_student_survey_attempt(
        self,
        survey_id: int,
        group_id: int,
        student_email: str,
        reopened_by_user_id: int,
    ) -> int:
        """Soft-delete active student answers so the survey can be answered again.

        Args:
            survey_id: Survey whose answers should be reopened.
            group_id: Group evaluated by the student.
            student_email: Student email.
            reopened_by_user_id: User performing the support action.

        Returns:
            int: Number of answer rows reopened.
        """

    def save_group_analysis(
        self,
        survey_id: int,
        group_id: int,
        analysis: str,
        student_comments: str | None,
    ) -> int:
        """Save qualitative analysis used by reports.

        Args:
            survey_id: Survey whose year and period are used.
            group_id: Group being analyzed.
            analysis: Qualitative analysis.
            student_comments: Optional relevant student comments.

        Returns:
            int: Identifier of the saved analysis row.
        """

    def upsert_weekly_tracking(self, data: dict[str, Any]) -> int:
        """Create or update one weekly syllabus tracking row.

        Args:
            data: Weekly tracking payload.

        Returns:
            int: Tracking row identifier.
        """

    def upsert_subject_qualitative(self, data: dict[str, Any]) -> int:
        """Create or update subject-level syllabus SWOT analysis.

        Args:
            data: SWOT payload.

        Returns:
            int: Qualitative row identifier.
        """

    def upsert_structural_observation(self, data: dict[str, Any]) -> int:
        """Create or update a structural syllabus observation.

        Args:
            data: Structural observation payload.

        Returns:
            int: Observation row identifier.
        """

    def get_tracking_report(self, filters: dict[str, Any]) -> dict[str, Any]:
        """Return syllabus bitacora data for institutional reports.

        Args:
            filters: Academic and organizational filter values.

        Returns:
            dict[str, Any]: Weekly, qualitative, and structural report data.
        """

    def get_dashboard(self, filters: dict[str, Any]) -> dict[str, Any]:
        """Return KPI and stacked-bar data for syllabus dashboards.

        Args:
            filters: Academic and organizational filter values.

        Returns:
            dict[str, Any]: Dashboard-ready aggregate data.
        """

    def get_filter_options(self) -> dict[str, Any]:
        """Return selectable filter values for the syllabus dashboard.

        Returns:
            dict[str, Any]: Filter options grouped by filter name.
        """
