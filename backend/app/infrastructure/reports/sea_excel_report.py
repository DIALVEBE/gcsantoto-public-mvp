"""Excel report generator for SEA official 2026 format."""

from io import BytesIO
from pathlib import Path
from typing import Any

from openpyxl import load_workbook


class XlsxSeaReportGenerator:
    """Builds SEA XLSX reports from official-format dashboard data."""

    def __init__(self, template_path: Path | None = None) -> None:
        self.template_path = (
            template_path
            or Path(__file__).resolve().parents[3]
            / "templates"
            / "2026_Formato_SEA.xlsx"
        )

    def build_word_report(self, dashboard: dict[str, Any]) -> bytes:
        """Render an XLSX report from SEA report data.

        The method name follows the shared report port used by the existing
        modules, although this implementation returns an Excel file.

        Args:
            dashboard: SEA report data with report, moments, and improvement actions.

        Returns:
            bytes: XLSX document content.
        """

        workbook = load_workbook(self.template_path)
        self._unmerge_dynamic_sheets(workbook)
        report = dashboard["report"]
        moments = dashboard.get("moment_entries", [])
        actions = dashboard.get("improvement_actions", [])

        self._fill_identification(workbook["Identificación del Programa"], report)
        self._fill_entry_sheet(workbook["Momento de Ingreso"], self._filter_moments(moments, "entry"))
        self._fill_permanence_sheet(workbook["Momento Permanencia"], self._filter_moments(moments, "permanence"))
        self._fill_graduation_sheet(workbook["Momento de egreso"], self._filter_moments(moments, "graduation"))
        self._fill_metaevaluation_sheet(workbook["Metaevaluación"], actions)

        output = BytesIO()
        workbook.save(output)
        return output.getvalue()

    def _unmerge_dynamic_sheets(self, workbook: Any) -> None:
        """Unmerge ranges so API-generated rows can be written safely.

        Args:
            workbook: OpenPyXL workbook loaded from the official template.
        """

        for sheet_name in [
            "Momento de Ingreso",
            "Momento Permanencia",
            "Momento de egreso",
            "Metaevaluación",
        ]:
            sheet = workbook[sheet_name]
            for cell_range in list(sheet.merged_cells.ranges):
                sheet.unmerge_cells(str(cell_range))

    def _fill_identification(self, sheet: Any, report: dict[str, Any]) -> None:
        """Fill report identification fields.

        Args:
            sheet: Identification worksheet.
            report: SEA report header row.
        """

        sheet["B6"] = report.get("program_name")
        sheet["B7"] = report.get("responsible_name")
        sheet["B8"] = report.get("program_level")
        sheet["B9"] = report.get("report_date")
        sheet["B10"] = report.get("academic_period")
        sheet["B11"] = report.get("program_level")
        sheet["B12"] = report.get("curriculum_committee_act_url")

    def _fill_entry_sheet(self, sheet: Any, rows: list[dict[str, Any]]) -> None:
        """Fill the entry moment sheet.

        Args:
            sheet: Entry worksheet.
            rows: Entry moment rows.
        """

        columns = [
            "profile", "profile_skill", "instrument", "indicator_type",
            "expected_students", "evaluated_students", "indicator_value",
            "result", "insights", "pedagogical_decision", "evidence_link",
        ]
        self._write_rows(sheet, rows, columns)

    def _fill_permanence_sheet(self, sheet: Any, rows: list[dict[str, Any]]) -> None:
        """Fill the permanence moment sheet.

        Args:
            sheet: Permanence worksheet.
            rows: Permanence moment rows.
        """

        columns = [
            "profile", "profile_skill", "instrument", "indicator_type",
            "indicator_formula", "result", "baseline", "insights",
            "curricular_adjustment", "evidence_link",
        ]
        if not rows:
            sheet["A4"] = "N/A"
            return
        self._write_rows(sheet, rows, columns)

    def _fill_graduation_sheet(self, sheet: Any, rows: list[dict[str, Any]]) -> None:
        """Fill the graduation moment sheet.

        Args:
            sheet: Graduation worksheet.
            rows: Graduation moment rows.
        """

        columns = [
            "profile", "profile_skill", "test_type", "instrument",
            "indicator_type", "indicator_formula", "result", "baseline",
            "achievement_percentage", "achievement_level", "improvement_strategy",
            "evidence_link",
        ]
        self._write_rows(sheet, rows, columns)

    def _fill_metaevaluation_sheet(self, sheet: Any, rows: list[dict[str, Any]]) -> None:
        """Fill the SEA metaevaluation sheet.

        Args:
            sheet: Metaevaluation worksheet.
            rows: Improvement action rows.
        """

        columns = [
            "moment_label", "impacted_competence", "key_finding", "gap_type",
            "improvement_action", "intervention_level", "responsible",
            "tracking_indicator", "baseline", "target", "verification_date",
            "status", "evidence_link", "global_improvement_indicator",
        ]
        normalized = []
        for row in rows:
            item = dict(row)
            item["moment_label"] = self._moment_label(item.get("moment_type"))
            normalized.append(item)
        self._write_rows(sheet, normalized, columns)

    def _write_rows(self, sheet: Any, rows: list[dict[str, Any]], columns: list[str]) -> None:
        """Write row dictionaries into an Excel worksheet.

        Args:
            sheet: Worksheet to write.
            rows: Row dictionaries.
            columns: Dictionary keys written from column A onward.
        """

        for row_index, row in enumerate(rows, start=4):
            for column_index, key in enumerate(columns, start=1):
                value = row.get(key)
                if value is not None:
                    sheet.cell(row=row_index, column=column_index).value = value

    def _filter_moments(self, rows: list[dict[str, Any]], moment_type: str) -> list[dict[str, Any]]:
        """Return rows for one SEA moment.

        Args:
            rows: All moment rows.
            moment_type: Moment to filter.

        Returns:
            list[dict[str, Any]]: Rows for the requested moment.
        """

        return [row for row in rows if row.get("moment_type") == moment_type]

    def _moment_label(self, moment_type: str | None) -> str:
        """Return official moment label for Excel output."""

        labels = {
            "entry": "Momento 1 (Ingreso)",
            "permanence": "Momento 2 (Permanencia)",
            "graduation": "Momento 3 (Egreso)",
        }
        return labels.get(moment_type or "", moment_type or "")
