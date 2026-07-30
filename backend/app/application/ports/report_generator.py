"""Report generation port for Word reports."""

from typing import Any, Protocol


class WordReportGenerator(Protocol):
    """Port used to render Word reports from dashboard data."""

    def build_word_report(self, dashboard: dict[str, Any]) -> bytes:
        """Build a Word report.

        Args:
            dashboard: Dashboard aggregate data used as the report source.

        Returns:
            bytes: DOCX file content.
        """


SyllabusReportGenerator = WordReportGenerator
