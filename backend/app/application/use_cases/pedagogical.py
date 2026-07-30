"""Use cases for pedagogical and didactic strategy follow-up."""

from re import sub
from typing import Any, BinaryIO
from unicodedata import combining, normalize

from app.application.ports.file_storage import FileStorage
from app.application.ports.pedagogical_repository import PedagogicalRepository
from app.application.ports.report_generator import WordReportGenerator
from app.application.use_cases.report_download import ReportDownload, build_report_download
from app.domain.pedagogical.entities import ClassroomProject, PedagogicalRecord, PedagogicalStrategy


class PedagogicalUseCases:
    """Coordinates pedagogical workflows without depending on FastAPI or SQL."""

    def __init__(
        self,
        repository: PedagogicalRepository,
        file_storage: FileStorage,
        report_generator: WordReportGenerator,
    ) -> None:
        self.repository = repository
        self.file_storage = file_storage
        self.report_generator = report_generator

    def list_strategies(self) -> list[PedagogicalStrategy]:
        """Return the active institutional strategy catalog.

        Returns:
            list[PedagogicalStrategy]: Strategies available for selection.
        """

        return self.repository.list_strategies()

    def get_strategy(self, strategy_id: int) -> PedagogicalStrategy:
        """Return detailed strategy information before teacher selection.

        Args:
            strategy_id: Strategy identifier.

        Returns:
            PedagogicalStrategy: Strategy details.
        """

        strategy = self.repository.get_strategy(strategy_id)
        if strategy is None:
            raise ValueError("Pedagogical strategy was not found or is inactive.")
        return strategy

    def create_record(self, data: dict[str, Any]) -> int:
        """Create a pedagogical strategy record.

        Args:
            data: Record payload with group, strategy, objective, results, and teacher.

        Returns:
            int: Created pedagogical record identifier.
        """

        strategy_ids = _normalize_strategy_ids(data.get("strategy_ids") or ([data["strategy_id"]] if data.get("strategy_id") else []))
        if not strategy_ids:
            raise ValueError("At least one pedagogical strategy must be selected.")
        selected_strategies = [self.get_strategy(strategy_id) for strategy_id in strategy_ids]
        other_detail = data.get("other_strategy_detail")
        if any(strategy.requires_custom_detail for strategy in selected_strategies) and not other_detail:
            raise ValueError("Other strategy detail is required for this strategy.")

        self._validate_percentages(
            data["high_result"],
            data["medium_result"],
            data["low_result"],
        )
        if data["population"] < 0:
            raise ValueError("Population cannot be negative.")

        record = PedagogicalRecord(
            year=data["year"],
            period=data["period"],
            group_id=data["group_id"],
            strategy_ids=strategy_ids,
            other_strategy_detail=other_detail,
            goal=data["goal"],
            description=data["description"],
            population=data["population"],
            obtained_results=data.get("obtained_results"),
            support_resource=data.get("support_resource"),
            high_result=data["high_result"],
            medium_result=data["medium_result"],
            low_result=data["low_result"],
            evidence=data.get("evidence") or "Pending upload",
        )
        return self.repository.create_record(record, teacher_id=data["teacher_id"])

    def create_classroom_project(self, data: dict[str, Any]) -> int:
        """Create a classroom project record for a teacher's group.

        Args:
            data: Classroom project payload with group, implementation, results,
                evidence reference, and teacher.

        Returns:
            int: Created classroom project identifier.
        """

        self._validate_percentages(
            data["high_result"],
            data["medium_result"],
            data["low_result"],
        )
        project = ClassroomProject(
            year=data["year"],
            period=data["period"],
            group_id=data["group_id"],
            project=data["project"],
            implementation=data["implementation"],
            high_result=data["high_result"],
            medium_result=data["medium_result"],
            low_result=data["low_result"],
            evidence=data.get("evidence") or "Pending upload",
        )
        return self.repository.create_classroom_project(project, teacher_id=data["teacher_id"])

    def get_group_teacher_id_for_scope(self, group_id: int, filters: dict[str, Any]) -> int:
        """Return the assigned teacher for a group inside an authorized scope.

        Args:
            group_id: Group identifier to resolve.
            filters: Role-scoped academic filters.

        Returns:
            int: Teacher assigned to the group.
        """

        return self.repository.get_group_teacher_id_for_scope(group_id, filters)

    def attach_evidence(
        self,
        record_id: int,
        uploaded_by_user_id: int,
        filename: str,
        content_type: str | None,
        stream: BinaryIO,
    ) -> int:
        """Save an uploaded evidence file and link it to a pedagogical record.

        Args:
            record_id: Pedagogical record identifier.
            uploaded_by_user_id: User uploading the evidence.
            filename: Original filename.
            content_type: MIME type.
            stream: Binary file stream.

        Returns:
            int: Evidence metadata identifier.
        """

        evidence = self.file_storage.save(
            owner_type="pedagogical",
            owner_id=record_id,
            filename=filename,
            content_type=content_type,
            stream=stream,
        )
        return self.repository.attach_evidence(record_id, evidence, uploaded_by_user_id)

    def attach_classroom_project_evidence(
        self,
        project_id: int,
        uploaded_by_user_id: int,
        filename: str,
        content_type: str | None,
        stream: BinaryIO,
    ) -> int:
        """Save an uploaded evidence file and link it to a classroom project.

        Args:
            project_id: Classroom project identifier.
            uploaded_by_user_id: User uploading the evidence.
            filename: Original filename.
            content_type: MIME type.
            stream: Binary file stream.

        Returns:
            int: Evidence metadata identifier.
        """

        evidence = self.file_storage.save(
            owner_type="classroom_project",
            owner_id=project_id,
            filename=filename,
            content_type=content_type,
            stream=stream,
        )
        return self.repository.attach_classroom_project_evidence(project_id, evidence, uploaded_by_user_id)

    def get_dashboard(self, filters: dict[str, Any]) -> dict[str, Any]:
        """Return dashboard aggregate data.

        Args:
            filters: Optional filter values.

        Returns:
            dict[str, Any]: Dashboard-ready data.
        """

        return self.repository.get_dashboard(filters)

    def build_report(self, filters: dict[str, Any]) -> bytes:
        """Build a Word report from dashboard data.

        Args:
            filters: Optional filter values.

        Returns:
            bytes: DOCX content.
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
        """Return filter options for pedagogical dashboards.

        Returns:
            dict[str, Any]: Filter options.
        """

        return self.repository.get_filter_options(filters)

    def _validate_percentages(self, high: int, medium: int, low: int) -> None:
        """Validate result percentages.

        Args:
            high: High result percentage.
            medium: Medium result percentage.
            low: Low result percentage.
        """

        values = [high, medium, low]
        if any(value < 0 or value > 100 for value in values):
            raise ValueError("Result percentages must be between 0 and 100.")
        if sum(values) > 100:
            raise ValueError("Result percentages cannot add up to more than 100.")


def _build_report_filename(dashboard: dict[str, Any]) -> str:
    """Build a meaningful pedagogical report filename.

    Args:
        dashboard: Dashboard data used to generate the report.

    Returns:
        str: Safe DOCX filename.
    """

    context = dashboard.get("report_context", {})
    filters = dashboard.get("filters", {})
    records = dashboard.get("records", [])
    projects = dashboard.get("classroom_projects", [])
    first_record = records[0] if records else {}
    first_project = projects[0] if projects else {}
    parts = ["informe", "estrategias", "pedagogicas"]
    program_name = context.get("program_name") or first_record.get("program_name") or first_project.get("program_name")
    if program_name:
        parts.append(str(program_name))
    elif filters.get("program_id"):
        parts.append(f"programa-{filters['program_id']}")
    subject_name = first_record.get("subject_name") or first_project.get("subject_name")
    if filters.get("subject_id") and subject_name:
        parts.append(str(subject_name))
    year = context.get("year") or first_record.get("year") or first_project.get("year") or filters.get("year")
    period = context.get("period") or first_record.get("period") or first_project.get("period") or filters.get("period")
    if year and period:
        parts.append(f"{year}-{period}")
    elif year:
        parts.append(str(year))
    return f"{_slugify_filename('-'.join(parts))}.docx"


def _normalize_strategy_ids(values: list[Any]) -> list[int]:
    """Return unique positive strategy identifiers preserving selection order."""

    result: list[int] = []
    for value in values:
        numeric_value = int(value)
        if numeric_value <= 0:
            raise ValueError("Pedagogical strategy identifiers must be positive.")
        if numeric_value not in result:
            result.append(numeric_value)
    return result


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
    return slug or "informe-estrategias-pedagogicas"
