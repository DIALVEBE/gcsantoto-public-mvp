"""Word report generator for environmental dimension dashboards."""

from io import BytesIO
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from docx import Document
from docx.shared import Inches

from app.infrastructure.reports.word_helpers import (
    add_institutional_table,
    add_page_break,
    apply_institutional_report_format,
    apply_template_or_use_content,
    default_template_path,
    document_to_bytes,
)

CHART_COLORS = ["#003B73", "#D6A629", "#2E6F73"]


class DocxEnvironmentalReportGenerator:
    """Builds DOCX environmental reports from dashboard aggregate data."""

    def __init__(self, template_path: Path | None = None) -> None:
        self.template_path = template_path or default_template_path()

    def build_word_report(self, dashboard: dict[str, Any]) -> bytes:
        """Render a Word report from environmental dashboard data.

        Args:
            dashboard: Aggregated environmental dashboard data.

        Returns:
            bytes: DOCX document content.
        """

        context = _build_report_context(dashboard)
        content = self._build_content_document(dashboard, context)
        document = apply_template_or_use_content(
            content,
            self.template_path,
            cover_title="DIMENSIÓN AMBIENTAL Y SOSTENIBLE EN EL CURRÍCULO",
            cover_subtitle=_build_cover_subtitle(context),
        )
        return document_to_bytes(document)

    def _build_content_document(self, dashboard: dict[str, Any], context: dict[str, Any]) -> Document:
        """Build the report body inserted into the template.

        Args:
            dashboard: Aggregated environmental dashboard data.
            context: Human-readable report context.

        Returns:
            Document: Report body document.
        """

        document = Document()
        add_page_break(document)
        document.add_heading("DIMENSIÓN AMBIENTAL Y SOSTENIBLE EN EL CURRÍCULO", level=1)
        self._add_presentation(document)
        self._add_context_table(document, context)
        self._add_summary(document, dashboard.get("kpis", {}), dashboard.get("result_distribution", {}))
        self._add_institutional_table(document, dashboard.get("records", []))
        chart = self._build_distribution_chart(dashboard.get("result_distribution", {}))
        if chart is not None:
            document.add_heading("RESULTADOS POR NIVEL DE DESEMPEÑO", level=2)
            document.add_paragraph("Gráfico 1. Distribución promedio de resultados reportados por los docentes.")
            document.add_picture(chart, width=Inches(5.8))
        self._add_records(document, dashboard.get("records", []))
        add_page_break(document)
        apply_institutional_report_format(document)
        return document

    def _add_presentation(self, document: Document) -> None:
        """Add institutional presentation, objective, and methodology sections.

        Args:
            document: Word document being built.
        """

        document.add_heading("PRESENTACIÓN", level=2)
        document.add_paragraph(
            "La formación ambiental y sostenible promueve la reflexión sobre la "
            "relación entre los seres humanos, el sistema natural y sus dimensiones "
            "culturales, económicas, políticas y territoriales. En el contexto de la "
            "Universidad Santo Tomás, este seguimiento permite reconocer cómo los "
            "espacios académicos incorporan acciones orientadas al cuidado de la casa "
            "común, la sostenibilidad y la responsabilidad social universitaria."
        )
        document.add_paragraph(
            "El presente informe consolida las estrategias registradas por los "
            "docentes para el periodo seleccionado. La información se organiza por "
            "semestre y espacio académico, incluyendo la descripción de la estrategia, "
            "los resultados obtenidos y los recursos de apoyo reportados."
        )
        document.add_heading("OBJETIVO", level=2)
        document.add_paragraph(
            "Presentar el avance de la dimensión ambiental y sostenible en el currículo "
            "del programa, de manera que el Comité Curricular pueda identificar "
            "fortalezas, evidencias y oportunidades de mejora."
        )
        document.add_heading("METODOLOGÍA", level=2)
        document.add_paragraph(
            "La información proviene de los registros activos cargados en la plataforma "
            "por grupo académico. Para cada registro se consideran la estrategia "
            "implementada, el Objetivo de Desarrollo Sostenible asociado, los resultados "
            "por nivel de desempeño y las evidencias o recursos de apoyo."
        )

    def _add_context_table(self, document: Document, context: dict[str, Any]) -> None:
        """Add general report metadata.

        Args:
            document: Word document being built.
            context: Human-readable report context inferred from dashboard rows.
        """

        document.add_heading("INFORMACIÓN GENERAL DEL REPORTE", level=2)
        add_institutional_table(
            document,
            headers=["Campo", "Información"],
            rows=[
                ["Programa académico", context.get("program_name") or "No especificado"],
                ["Facultad", context.get("faculty_name") or "No especificada"],
                ["División", context.get("division_name") or "No especificada"],
                ["Sede o seccional", context.get("headquarter_name") or "No especificada"],
                ["Periodo académico", _format_period(context.get("year"), context.get("period"))],
            ],
            empty_message="No hay información general registrada para el reporte.",
        )

    def _add_summary(
        self,
        document: Document,
        kpis: dict[str, Any],
        distribution: dict[str, Any],
    ) -> None:
        """Add the academic summary indicators for the report.

        Args:
            document: Word document being built.
            kpis: Dashboard KPI values.
            distribution: Average high, medium, and low results.
        """

        document.add_heading("RESUMEN DEL SEGUIMIENTO", level=2)
        add_institutional_table(
            document,
            headers=["Indicador", "Resultado"],
            rows=[
                ["Registros ambientales consolidados", kpis.get("records_count", 0)],
                ["Grupos académicos con seguimiento", kpis.get("groups_count", 0)],
                ["Docentes que registraron información", kpis.get("teachers_count", 0)],
                ["Espacios académicos reportados", kpis.get("subjects_count", 0)],
                ["Evidencias cargadas", kpis.get("evidence_count", 0)],
                ["Promedio de resultados altos", _format_percent(distribution.get("high", 0))],
                ["Promedio de resultados medios", _format_percent(distribution.get("medium", 0))],
                ["Promedio de resultados bajos", _format_percent(distribution.get("low", 0))],
            ],
            empty_message="No se encontraron indicadores para el seguimiento ambiental.",
        )

    def _add_institutional_table(self, document: Document, records: list[dict[str, Any]]) -> None:
        """Add the institutional environmental table used by program reports."""

        document.add_heading("ESTRATEGIAS AMBIENTALES POR ESPACIO ACADÉMICO", level=2)
        rows = [
            [
                record.get("semester", ""),
                record.get("subject_name", ""),
                record.get("description") or record.get("strategy") or "",
                record.get("obtained_results") or "",
                _support_resource(record),
            ]
            for record in records
        ]
        add_institutional_table(
            document,
            [
                "Semestre",
                "Denominación del espacio académico",
                "Descripción",
                "Resultados obtenidos",
                "Recursos de apoyo",
            ],
            rows,
            "No se encontraron registros ambientales para los filtros seleccionados.",
        )

    def _build_distribution_chart(self, distribution: dict[str, Any]) -> BytesIO | None:
        """Build a result distribution bar chart.

        Args:
            distribution: Average high/medium/low result values.

        Returns:
            BytesIO | None: PNG stream or None when no data exists.
        """

        if not distribution:
            return None

        labels = ["Alto", "Medio", "Bajo"]
        values = [
            float(distribution.get("high", 0)),
            float(distribution.get("medium", 0)),
            float(distribution.get("low", 0)),
        ]
        if sum(values) == 0:
            return None

        fig, axis = plt.subplots(figsize=(7, 3.5))
        bars = axis.bar(labels, values, color=CHART_COLORS)
        axis.set_ylim(0, 100)
        axis.set_ylabel("Porcentaje promedio")
        axis.set_title("Distribución promedio de resultados ambientales")
        axis.spines["top"].set_visible(False)
        axis.spines["right"].set_visible(False)
        for bar, value in zip(bars, values, strict=True):
            axis.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 2,
                _format_percent(value),
                ha="center",
                va="bottom",
                fontsize=9,
            )
        fig.tight_layout()

        image = BytesIO()
        fig.savefig(image, format="png", dpi=160)
        plt.close(fig)
        image.seek(0)
        return image

    def _add_records(self, document: Document, records: list[dict[str, Any]]) -> None:
        """Add detailed environmental records to the report.

        Args:
            document: Word document being built.
            records: Environmental record rows.
        """

        document.add_heading("DETALLE POR GRUPO Y DOCENTE", level=2)
        if not records:
            document.add_paragraph("No se encontraron registros ambientales para los filtros seleccionados.")
            return

        for record in records:
            title = f"{record.get('subject_name', 'Espacio académico')} - Grupo {record.get('group_name', '')}"
            document.add_heading(title, level=3)
            add_institutional_table(
                document,
                headers=["Campo", "Información"],
                rows=[
                    ["Año académico", record.get("year", "")],
                    ["Periodo", record.get("period", "")],
                    ["Semestre", record.get("semester", "")],
                    ["Grupo", record.get("group_name", "")],
                    ["Programa", record.get("program_name", "")],
                    ["Docente", record.get("teacher_name", "")],
                    ["ODS trabajados", record.get("sdg_names") or record.get("sdg_name", "")],
                    ["Estrategia", record.get("strategy", "")],
                    ["Descripción", record.get("description", "")],
                    ["Resultados obtenidos", record.get("obtained_results", "")],
                    ["Recurso de apoyo", record.get("support_resource", "")],
                    [
                        "Resultados reportados",
                        (
                            f"Alto {_format_percent(record.get('high_result', 0))}; "
                            f"Medio {_format_percent(record.get('medium_result', 0))}; "
                            f"Bajo {_format_percent(record.get('low_result', 0))}"
                        ),
                    ],
                    ["Evidencias entregadas", _evidence_files_text(record)],
                ],
                empty_message="No hay detalle registrado para este grupo.",
            )


def _build_report_context(dashboard: dict[str, Any]) -> dict[str, Any]:
    """Infer human-readable report context from dashboard data.

    Args:
        dashboard: Dashboard aggregate data.

    Returns:
        dict[str, Any]: Context values for cover and metadata tables.
    """

    records = dashboard.get("records", [])
    first_record = records[0] if records else {}
    context = dashboard.get("report_context", {})
    filters = dashboard.get("filters", {})
    return {
        "program_name": context.get("program_name") or first_record.get("program_name"),
        "faculty_name": context.get("faculty_name") or first_record.get("faculty_name"),
        "division_name": context.get("division_name") or first_record.get("division_name"),
        "headquarter_name": context.get("headquarter_name") or first_record.get("headquarter_name"),
        "year": context.get("year") or first_record.get("year") or filters.get("year"),
        "period": context.get("period") or first_record.get("period") or filters.get("period"),
        "cohort": context.get("cohort") or filters.get("cohort"),
    }


def _build_cover_subtitle(context: dict[str, Any]) -> str:
    """Build the report cover subtitle from context values.

    Args:
        context: Human-readable report context.

    Returns:
        str: Cover subtitle.
    """

    parts = [
        context.get("program_name") or "Programa académico",
        _format_period(context.get("year"), context.get("period")),
    ]
    return " | ".join(str(part) for part in parts if part)


def _format_period(year: Any, period: Any) -> str:
    """Format an academic period value for display.

    Args:
        year: Academic year.
        period: Academic period.

    Returns:
        str: Human-readable period.
    """

    if year and period:
        return f"{year}-{period}"
    if year:
        return str(year)
    return "No especificado"


def _format_percent(value: Any) -> str:
    """Format a numeric value as a percentage.

    Args:
        value: Numeric percentage value.

    Returns:
        str: Percentage text.
    """

    try:
        number = float(value or 0)
    except (TypeError, ValueError):
        number = 0
    return f"{number:.0f}%" if number.is_integer() else f"{number:.2f}%"


def _support_resource(record: dict[str, Any]) -> str:
    """Return the best available support resource text for a record.

    Args:
        record: Environmental dashboard row.

    Returns:
        str: Support resource or evidence summary.
    """

    parts = []
    if record.get("support_resource"):
        parts.append(str(record["support_resource"]))
    if record.get("evidence") and record.get("evidence") != "Pending upload":
        parts.append(str(record["evidence"]))
    evidence_text = _evidence_files_text(record)
    if evidence_text != "Sin evidencia física cargada":
        parts.append(evidence_text)
    return " | ".join(parts)


def _evidence_files_text(record: dict[str, Any]) -> str:
    """Return uploaded evidence filenames for display in the Word report.

    Args:
        record: Environmental dashboard row.

    Returns:
        str: Evidence filename list or fallback text.
    """

    files = record.get("evidence_files") or []
    if isinstance(files, list) and files:
        names = [str(file.get("original_filename")) for file in files if isinstance(file, dict) and file.get("original_filename")]
        if names:
            return "; ".join(names)
    evidence_count = int(record.get("evidence_files_count") or 0)
    if evidence_count:
        return f"{evidence_count} archivo(s) de evidencia cargado(s)"
    if record.get("evidence") and record.get("evidence") != "Pending upload":
        return str(record["evidence"])
    return "Sin evidencia física cargada"
