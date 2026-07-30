"""Use cases for entrepreneurship and innovation follow-up."""

from re import sub
from typing import Any, BinaryIO
from unicodedata import combining, normalize

from app.application.ports.file_storage import FileStorage
from app.application.ports.innovation_repository import InnovationRepository
from app.application.ports.report_generator import WordReportGenerator
from app.application.use_cases.report_download import ReportDownload, build_report_download
from app.domain.innovation.entities import InnovationRecord


_NOT_IMPLEMENTED_STRATEGY = "No se implementó iniciativa de emprendimiento o innovación"
_NOT_IMPLEMENTED_DESCRIPTION = (
    "No se implementaron actividades de emprendimiento o innovación en este periodo. Es importante promover "
    "experiencias que acerquen a los estudiantes a la identificación de oportunidades, la creatividad, la solución de "
    "problemas, el desarrollo de prototipos y la construcción de propuestas con valor para su contexto académico y "
    "profesional."
)


class InnovationUseCases:
    """Coordinates innovation workflows without depending on FastAPI or SQL."""

    def __init__(
        self,
        repository: InnovationRepository,
        file_storage: FileStorage,
        report_generator: WordReportGenerator,
    ) -> None:
        self.repository = repository
        self.file_storage = file_storage
        self.report_generator = report_generator

    def create_record(self, data: dict[str, Any]) -> int:
        """Create an entrepreneurship or innovation initiative record.

        Args:
            data: Record payload with scope, initiative, results, and leader.

        Returns:
            int: Created innovation record identifier.
        """

        implemented = _to_bool(data.get("implemented", True))
        if data.get("group_id") is None:
            raise ValueError("Innovation records must be linked to an academic group.")
        if implemented and not (data.get("strategy") or "").strip():
            raise ValueError("Strategy is required when an entrepreneurship or innovation initiative was implemented.")
        if implemented and not (data.get("description") or "").strip():
            raise ValueError("Description is required when an entrepreneurship or innovation initiative was implemented.")

        high_result = (data.get("high_result") or 0) if not implemented else data.get("high_result")
        medium_result = (data.get("medium_result") or 0) if not implemented else data.get("medium_result")
        low_result = (data.get("low_result") or 0) if not implemented else data.get("low_result")
        if high_result is None or medium_result is None or low_result is None:
            raise ValueError("Result percentages are required when an entrepreneurship or innovation initiative was implemented.")
        self._validate_percentages(
            high_result,
            medium_result,
            low_result,
        )

        record = InnovationRecord(
            year=data["year"],
            period=data["period"],
            program_id=None,
            group_id=data["group_id"],
            implemented=implemented,
            strategy=(data.get("strategy") or _NOT_IMPLEMENTED_STRATEGY).strip(),
            description=(data.get("description") or _NOT_IMPLEMENTED_DESCRIPTION).strip(),
            high_result=high_result,
            medium_result=medium_result,
            low_result=low_result,
            evidence=(data.get("evidence") or "Pending upload") if implemented else "No aplica: iniciativa no implementada.",
        )
        return self.repository.create_record(record, leader_id=data["leader_id"])

    def assert_group_in_scope(self, group_id: int, filters: dict[str, Any]) -> None:
        """Validate that a group belongs to the authenticated user's scope.

        Args:
            group_id: Group identifier to validate.
            filters: Role-scoped academic filters.
        """

        self.repository.assert_group_in_scope(group_id, filters)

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
        """Save an uploaded evidence file and link it to an innovation record.

        Args:
            record_id: Innovation record identifier.
            uploaded_by_user_id: User uploading the evidence.
            filename: Original filename.
            content_type: MIME type.
            stream: Binary file stream.

        Returns:
            int: Evidence metadata identifier.
        """

        evidence = self.file_storage.save(
            owner_type="innovation_entrepreneurship",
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
        """Return filter options for innovation dashboards.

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
    """Build a meaningful innovation report filename.

    Args:
        dashboard: Dashboard data used to generate the report.

    Returns:
        str: Safe DOCX filename.
    """

    context = dashboard.get("report_context", {})
    filters = dashboard.get("filters", {})
    parts = ["informe", "emprendimiento", "innovacion"]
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
    return slug or "informe-emprendimiento-innovacion"


def _to_bool(value: Any) -> bool:
    """Convert API and form-like values into a real boolean."""

    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() not in {"false", "0", "no", "n", "off"}
    return bool(value)
