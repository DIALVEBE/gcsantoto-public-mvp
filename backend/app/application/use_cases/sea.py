"""Use cases for SEA route follow-up."""

from datetime import date
from re import sub
from typing import Any, BinaryIO
from unicodedata import combining, normalize

from app.application.ports.file_storage import FileStorage
from app.application.ports.report_generator import WordReportGenerator
from app.application.ports.sea_repository import SeaRepository
from app.application.use_cases.report_download import ReportDownload, build_report_download
from app.domain.sea.entities import SeaImprovementAction, SeaMomentEntry, SeaReport


class SeaUseCases:
    """Coordinates SEA workflows without depending on FastAPI or SQL."""

    def __init__(
        self,
        repository: SeaRepository,
        file_storage: FileStorage,
        excel_report_generator: WordReportGenerator,
        word_report_generator: WordReportGenerator | None = None,
    ) -> None:
        self.repository = repository
        self.file_storage = file_storage
        self.excel_report_generator = excel_report_generator
        self.word_report_generator = word_report_generator or excel_report_generator

    def upsert_report(self, data: dict[str, Any]) -> int:
        """Create or replace a SEA report using the official 2026 format.

        Args:
            data: Report payload with identification, moments, and improvement actions.

        Returns:
            int: SEA report identifier.
        """

        program_level = data["program_level"]
        moment_entries = [
            SeaMomentEntry(
                moment_type=item["moment_type"],
                row_order=item.get("row_order") or index + 1,
                data=item,
            )
            for index, item in enumerate(data.get("moment_entries", []))
        ]
        self._validate_moments(program_level, moment_entries)

        improvement_actions = [
            SeaImprovementAction(
                moment_type=item["moment_type"],
                row_order=item.get("row_order") or index + 1,
                data=item,
            )
            for index, item in enumerate(data.get("improvement_actions", []))
        ]

        report_date = data["report_date"]
        if isinstance(report_date, str):
            report_date = date.fromisoformat(report_date)

        report = SeaReport(
            year=data["year"],
            period=data["period"],
            academic_period=data["academic_period"],
            program_id=data["program_id"],
            study_plan_id=data.get("study_plan_id"),
            responsible_user_id=data.get("responsible_user_id"),
            program_level=program_level,
            report_date=report_date,
            curriculum_committee_act_url=data.get("curriculum_committee_act_url"),
            sea_test_question_bank_id=data.get("sea_test_question_bank_id"),
            sea_test_survey_id=data.get("sea_test_survey_id"),
            evaluation_observations=data.get("evaluation_observations"),
            meta_conclusions=data.get("meta_conclusions"),
            meta_observations=data.get("meta_observations"),
            moment_entries=moment_entries,
            improvement_actions=improvement_actions,
        )
        return self.repository.upsert_report(report, created_by_user_id=data["created_by_user_id"])

    def assert_program_in_scope(self, program_id: int, filters: dict[str, Any]) -> None:
        """Validate that a program belongs to the authenticated user's scope.

        Args:
            program_id: Program identifier to validate.
            filters: Role-scoped academic filters.
        """

        self.repository.assert_program_in_scope(program_id, filters)

    def attach_evidence(
        self,
        report_id: int,
        uploaded_by_user_id: int,
        filename: str,
        content_type: str | None,
        stream: BinaryIO,
    ) -> int:
        """Save an uploaded evidence file and link it to a SEA report.

        Args:
            report_id: SEA report identifier.
            uploaded_by_user_id: User uploading the evidence.
            filename: Original filename.
            content_type: MIME type.
            stream: Binary file stream.

        Returns:
            int: Evidence metadata identifier.
        """

        evidence = self.file_storage.save(
            owner_type="sea",
            owner_id=report_id,
            filename=filename,
            content_type=content_type,
            stream=stream,
        )
        return self.repository.attach_evidence(report_id, evidence, uploaded_by_user_id)

    def get_report(self, report_id: int) -> dict[str, Any]:
        """Return one SEA report with nested sections."""

        return self.repository.get_report(report_id)

    def get_dashboard(self, filters: dict[str, Any]) -> dict[str, Any]:
        """Return dashboard aggregate data."""

        return self.repository.get_dashboard(filters)

    def build_excel_report(self, report_id: int) -> bytes:
        """Build an official SEA Excel report.

        Args:
            report_id: SEA report identifier.

        Returns:
            bytes: XLSX file content.
        """

        return self.excel_report_generator.build_word_report(self.repository.get_report(report_id))

    def build_word_report(self, report_id: int) -> bytes:
        """Build an institutional SEA Word report.

        Args:
            report_id: SEA report identifier.

        Returns:
            bytes: DOCX file content.
        """

        return self.word_report_generator.build_word_report(self.repository.get_report(report_id))

    def build_word_report_download(self, report_id: int, include_attachments: bool) -> ReportDownload:
        """Build a SEA Word report download with optional evidence attachments.

        Args:
            report_id: SEA report identifier.
            include_attachments: Whether evidence files should be packaged.

        Returns:
            ReportDownload: Download bytes, filename, and media type.
        """

        report_data = self.repository.get_report(report_id)
        filename = _build_report_filename(report_data)
        report_content = self.word_report_generator.build_word_report(report_data)
        return build_report_download(
            report_content,
            filename,
            _download_dashboard_from_report(report_data),
            include_attachments,
        )

    def get_filter_options(self, filters: dict[str, Any] | None = None) -> dict[str, Any]:
        """Return filter options for SEA dashboards."""

        return self.repository.get_filter_options(filters)

    def get_study_plan_entry_profile(self, study_plan_id: int, filters: dict[str, Any]) -> dict[str, Any]:
        """Return one study-plan entry profile for SEA entry-moment evaluation."""

        return self.repository.get_study_plan_entry_profile(study_plan_id, filters)

    def update_study_plan_entry_profile(
        self,
        study_plan_id: int,
        entry_profile: str | None,
        actor_id: int,
        filters: dict[str, Any],
    ) -> dict[str, Any]:
        """Update a study-plan entry profile after normalizing empty text."""

        cleaned_profile = (entry_profile or "").strip() or None
        return self.repository.update_study_plan_entry_profile(study_plan_id, cleaned_profile, actor_id, filters)

    def _validate_moments(self, program_level: str, entries: list[SeaMomentEntry]) -> None:
        """Validate moment rules from the SEA instructions.

        Args:
            program_level: Pregrado or Posgrado.
            entries: SEA moment rows.
        """

        allowed = {"entry", "permanence", "graduation"}
        moment_types = {entry.moment_type for entry in entries}
        if not moment_types.issubset(allowed):
            raise ValueError("SEA moment_type must be entry, permanence, or graduation.")
        if "entry" not in moment_types or "graduation" not in moment_types:
            raise ValueError("SEA reports require entry and graduation moments.")
        if program_level == "Pregrado" and "permanence" not in moment_types:
            raise ValueError("Undergraduate SEA reports require the permanence moment.")


def _build_report_filename(report_data: dict[str, Any]) -> str:
    """Build a meaningful SEA Word report filename.

    Args:
        report_data: SEA report payload with header metadata.

    Returns:
        str: Safe DOCX filename.
    """

    report = report_data.get("report", {})
    parts = ["informe", "ruta", "sea"]
    if report.get("program_name"):
        parts.append(str(report["program_name"]))
    if report.get("year") and report.get("period"):
        parts.append(f"{report['year']}-{report['period']}")
    elif report.get("academic_period"):
        parts.append(str(report["academic_period"]))
    return f"{_slugify_filename('-'.join(parts))}.docx"


def _download_dashboard_from_report(report_data: dict[str, Any]) -> dict[str, Any]:
    """Adapt one SEA report to the common ZIP attachment helper shape.

    Args:
        report_data: SEA report payload with evidence metadata.

    Returns:
        dict[str, Any]: Minimal dashboard-like payload for evidence packaging.
    """

    report = report_data.get("report", {})
    return {
        "records": [
            {
                "id": report.get("id"),
                "subject_name": report.get("program_name"),
                "strategy": "Ruta SEA",
                "evidence_files": report_data.get("evidence_files", []),
            }
        ]
    }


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
    return slug or "informe-ruta-sea"
