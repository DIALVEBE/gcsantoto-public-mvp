"""Use cases for curriculum internationalization follow-up."""

from re import sub
from typing import Any, BinaryIO
from unicodedata import combining, normalize

from app.application.ports.file_storage import FileStorage
from app.application.ports.internationalization_repository import InternationalizationRepository
from app.application.ports.report_generator import WordReportGenerator
from app.application.use_cases.report_download import ReportDownload, build_report_download
from app.domain.internationalization.entities import (
    InternationalizationCategory,
    InternationalizationRecord,
)


class InternationalizationUseCases:
    """Coordinates internationalization workflows without depending on FastAPI or SQL."""

    def __init__(
        self,
        repository: InternationalizationRepository,
        file_storage: FileStorage,
        report_generator: WordReportGenerator,
    ) -> None:
        self.repository = repository
        self.file_storage = file_storage
        self.report_generator = report_generator

    def list_categories(self) -> list[InternationalizationCategory]:
        """Return the active internationalization category catalog.

        Returns:
            list[InternationalizationCategory]: Categories available for selection.
        """

        return self.repository.list_categories()

    def get_category(self, category_id: int) -> InternationalizationCategory:
        """Return detailed category information before teacher selection.

        Args:
            category_id: Category identifier.

        Returns:
            InternationalizationCategory: Category details.
        """

        category = self.repository.get_category(category_id)
        if category is None:
            raise ValueError("Internationalization category was not found or is inactive.")
        return category

    def create_record(self, data: dict[str, Any]) -> int:
        """Create an internationalization record.

        Args:
            data: Record payload with category, scope, results, and teacher.

        Returns:
            int: Created internationalization record identifier.
        """

        category_ids = _normalize_category_ids(data.get("category_ids") or ([data["category_id"]] if data.get("category_id") else []))
        if not category_ids:
            raise ValueError("At least one internationalization category must be selected.")
        for category_id in category_ids:
            self.get_category(category_id)
        if data.get("group_id") is None:
            raise ValueError("Internationalization records must be linked to an academic group.")

        self._validate_percentages(
            data["high_result"],
            data["medium_result"],
            data["low_result"],
        )

        record = InternationalizationRecord(
            year=data["year"],
            period=data["period"],
            program_id=None,
            group_id=data["group_id"],
            category_ids=category_ids,
            description=data["description"],
            obtained_results=data.get("obtained_results"),
            support_resource=data.get("support_resource"),
            high_result=data["high_result"],
            medium_result=data["medium_result"],
            low_result=data["low_result"],
            evidence=data.get("evidence") or "Pending upload",
        )
        return self.repository.create_record(record, teacher_id=data["teacher_id"])

    def get_group_teacher_id_for_scope(self, group_id: int, filters: dict[str, Any]) -> int:
        """Return the assigned teacher for a group inside an authorized scope.

        Args:
            group_id: Group identifier to resolve.
            filters: Role-scoped academic filters.

        Returns:
            int: Teacher assigned to the group.
        """

        return self.repository.get_group_teacher_id_for_scope(group_id, filters)

    def assert_program_in_scope(self, program_id: int, filters: dict[str, Any]) -> None:
        """Validate that a program belongs to the authenticated user's scope.

        Args:
            program_id: Program identifier to validate.
            filters: Role-scoped academic filters.
        """

        self.repository.assert_program_in_scope(program_id, filters)

    def attach_evidence(
        self,
        record_id: int,
        uploaded_by_user_id: int,
        filename: str,
        content_type: str | None,
        stream: BinaryIO,
    ) -> int:
        """Save an uploaded evidence file and link it to an internationalization record.

        Args:
            record_id: Internationalization record identifier.
            uploaded_by_user_id: User uploading the evidence.
            filename: Original filename.
            content_type: MIME type.
            stream: Binary file stream.

        Returns:
            int: Evidence metadata identifier.
        """

        evidence = self.file_storage.save(
            owner_type="internationalization",
            owner_id=record_id,
            filename=filename,
            content_type=content_type,
            stream=stream,
        )
        return self.repository.attach_evidence(record_id, evidence, uploaded_by_user_id)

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
        """Return filter options for internationalization dashboards.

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
    """Build a meaningful internationalization report filename.

    Args:
        dashboard: Dashboard data used to generate the report.

    Returns:
        str: Safe DOCX filename.
    """

    context = dashboard.get("report_context", {})
    filters = dashboard.get("filters", {})
    parts = ["informe", "internacionalizacion", "curriculo"]
    program_name = context.get("program_name")
    if program_name:
        parts.append(str(program_name))
    elif filters.get("program_id"):
        parts.append(f"programa-{filters['program_id']}")
    year = context.get("year") or filters.get("year")
    period = context.get("period") or filters.get("period")
    if year and period:
        parts.append(f"{year}-{period}")
    elif year:
        parts.append(str(year))
    return f"{_slugify_filename('-'.join(parts))}.docx"


def _normalize_category_ids(values: list[Any]) -> list[int]:
    """Return unique positive category identifiers preserving selection order."""

    result: list[int] = []
    for value in values:
        numeric_value = int(value)
        if numeric_value <= 0:
            raise ValueError("Internationalization category identifiers must be positive.")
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
    return slug or "informe-internacionalizacion-curriculo"
