"""Word report generator for curriculum internationalization dashboards."""

import json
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


CHART_COLORS = ["#003B73", "#D6A629", "#2E6F73", "#2563EB", "#6B7280", "#7C3AED"]


class DocxInternationalizationReportGenerator:
    """Builds DOCX internationalization reports from dashboard aggregate data."""

    def __init__(self, template_path: Path | None = None) -> None:
        self.template_path = template_path or default_template_path()

    def build_word_report(self, dashboard: dict[str, Any]) -> bytes:
        """Render a Word report from internationalization dashboard data.

        Args:
            dashboard: Aggregated internationalization dashboard data.

        Returns:
            bytes: DOCX document content.
        """

        context = _build_report_context(dashboard)
        content = self._build_content_document(dashboard, context)
        document = apply_template_or_use_content(
            content,
            self.template_path,
            cover_title="INTERNACIONALIZACIÓN DEL CURRÍCULO",
            cover_subtitle=_build_cover_subtitle(context),
        )
        return document_to_bytes(document)

    def _build_content_document(self, dashboard: dict[str, Any], context: dict[str, Any]) -> Document:
        """Build the report body inserted into the institutional template.

        Args:
            dashboard: Aggregated internationalization dashboard data.
            context: Human-readable report context.

        Returns:
            Document: Report body document.
        """

        document = Document()
        add_page_break(document)
        document.add_heading("SEGUIMIENTO A LA INTERNACIONALIZACIÓN DEL CURRÍCULO", level=1)
        self._add_presentation(document)
        self._add_context_table(document, context)
        self._add_summary(document, dashboard.get("kpis", {}), dashboard.get("result_distribution", {}))
        self._add_category_table(document, dashboard.get("records", []))

        result_chart = self._build_result_chart(dashboard.get("result_distribution", {}))
        if result_chart is not None:
            document.add_heading("RESULTADOS POR NIVEL DE DESEMPEÑO", level=2)
            document.add_paragraph("Gráfico 1. Distribución promedio de resultados reportados por los docentes.")
            document.add_picture(result_chart, width=Inches(5.8))

        category_chart = self._build_category_chart(dashboard.get("category_distribution", []))
        if category_chart is not None:
            document.add_heading("FRECUENCIA POR CATEGORÍA", level=2)
            document.add_paragraph("Gráfico 2. Categorías de internacionalización más reportadas.")
            document.add_picture(category_chart, width=Inches(5.8))

        self._add_detailed_records(document, dashboard.get("records", []))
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
            "La internacionalización del currículo fortalece la formación integral al incorporar "
            "perspectivas globales, interculturales, disciplinares y comunicativas en los espacios "
            "académicos. Este seguimiento permite reconocer las acciones desarrolladas por los "
            "programas para ampliar referentes internacionales y enriquecer las experiencias de "
            "aprendizaje de los estudiantes."
        )
        document.add_paragraph(
            "El presente informe consolida los registros activos cargados en la plataforma para el "
            "periodo seleccionado. La información se organiza por programa, espacio académico, grupo "
            "y categoría, incluyendo descripción, resultados, recursos de apoyo y evidencias reportadas."
        )
        document.add_heading("OBJETIVO", level=2)
        document.add_paragraph(
            "Presentar el avance de las acciones de internacionalización del currículo para apoyar "
            "la toma de decisiones del programa académico, identificar fortalezas y orientar acciones "
            "de mejora curricular."
        )
        document.add_heading("METODOLOGÍA", level=2)
        document.add_paragraph(
            "La información proviene de los registros realizados por docentes o líderes autorizados. "
            "Los resultados se consolidan por categoría y se complementan con indicadores de "
            "participación, evidencias cargadas y distribución de resultados alto, medio y bajo."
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
        """Add academic summary indicators for the report.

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
                ["Registros de internacionalización consolidados", kpis.get("records_count", 0)],
                ["Programas con seguimiento", kpis.get("programs_count", 0)],
                ["Grupos académicos con seguimiento", kpis.get("groups_count", 0)],
                ["Docentes asociados", kpis.get("teachers_count", 0)],
                ["Espacios académicos reportados", kpis.get("subjects_count", 0)],
                ["Evidencias cargadas", kpis.get("evidence_count", 0)],
                ["Promedio de resultados altos", _format_percent(distribution.get("high", 0))],
                ["Promedio de resultados medios", _format_percent(distribution.get("medium", 0))],
                ["Promedio de resultados bajos", _format_percent(distribution.get("low", 0))],
            ],
            empty_message="No se encontraron indicadores para el seguimiento de internacionalización.",
        )

    def _add_category_table(self, document: Document, records: list[dict[str, Any]]) -> None:
        """Add the institutional table grouped by academic space and category.

        Args:
            document: Word document being built.
            records: Internationalization dashboard rows.
        """

        document.add_heading("ACCIONES DE INTERNACIONALIZACIÓN POR ESPACIO ACADÉMICO", level=2)
        rows = [
            [
                record.get("semester", ""),
                record.get("subject_name") or "Registro a nivel de programa",
                record.get("group_name") or "No aplica",
                record.get("category_names") or record.get("category_name", ""),
                record.get("description", ""),
                record.get("obtained_results") or _result_distribution(record),
                _support_resource(record),
            ]
            for record in records
        ]
        add_institutional_table(
            document,
            [
                "Semestre",
                "Espacio académico",
                "Grupo",
                "Categoría",
                "Descripción",
                "Resultados obtenidos",
                "Recursos de apoyo",
            ],
            rows,
            "No se encontraron registros de internacionalización para los filtros seleccionados.",
        )

    def _build_result_chart(self, distribution: dict[str, Any]) -> BytesIO | None:
        """Build a high/medium/low result distribution chart.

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
        bars = axis.bar(labels, values, color=CHART_COLORS[:3])
        axis.set_ylim(0, 100)
        axis.set_ylabel("Porcentaje promedio")
        axis.set_title("Distribución promedio de resultados de internacionalización")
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

    def _build_category_chart(self, rows: list[dict[str, Any]]) -> BytesIO | None:
        """Build a category frequency chart.

        Args:
            rows: Category distribution rows from the dashboard.

        Returns:
            BytesIO | None: PNG stream or None when no data exists.
        """

        if not rows:
            return None

        selected_rows = rows[:10]
        labels = [str(row.get("category_name", ""))[:46] for row in selected_rows]
        values = [int(row.get("total", 0) or 0) for row in selected_rows]
        if sum(values) == 0:
            return None

        fig, axis = plt.subplots(figsize=(8, 4.5))
        bars = axis.barh(labels, values, color=CHART_COLORS[0])
        axis.invert_yaxis()
        axis.set_xlabel("Registros")
        axis.set_title("Categorías más reportadas")
        axis.spines["top"].set_visible(False)
        axis.spines["right"].set_visible(False)
        for bar, value in zip(bars, values, strict=True):
            axis.text(value + 0.05, bar.get_y() + bar.get_height() / 2, str(value), va="center", fontsize=9)
        fig.tight_layout()

        image = BytesIO()
        fig.savefig(image, format="png", dpi=160)
        plt.close(fig)
        image.seek(0)
        return image

    def _add_detailed_records(self, document: Document, records: list[dict[str, Any]]) -> None:
        """Add detailed internationalization records grouped by owner.

        Args:
            document: Word document being built.
            records: Internationalization record rows.
        """

        document.add_heading("DETALLE POR GRUPO, PROGRAMA Y DOCENTE", level=2)
        if not records:
            document.add_paragraph("No se encontraron registros de internacionalización para los filtros seleccionados.")
            return

        for record in records:
            subject = record.get("subject_name") or record.get("program_name") or "Programa académico"
            group = f" - Grupo {record.get('group_name')}" if record.get("group_name") else " - Nivel programa"
            document.add_heading(f"{subject}{group}", level=3)
            add_institutional_table(
                document,
                headers=["Campo", "Información"],
                rows=[
                    ["Año académico", record.get("year", "")],
                    ["Periodo", record.get("period", "")],
                    ["Semestre", record.get("semester", "") or "No aplica"],
                    ["Grupo", record.get("group_name", "") or "No aplica"],
                    ["Programa", record.get("program_name", "")],
                    ["Docente o responsable", record.get("teacher_name", "")],
                    ["Categorías", record.get("category_names") or record.get("category_name", "")],
                    ["Descripción", record.get("description", "")],
                    ["Resultados obtenidos", record.get("obtained_results", "")],
                    ["Resultados reportados", _result_distribution(record)],
                    ["Recurso de apoyo", record.get("support_resource", "")],
                    ["Evidencias entregadas", _evidence_files_text(record)],
                ],
                empty_message="No hay detalle registrado para este seguimiento.",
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
    if period:
        return f"Periodo {period}"
    return "No especificado"


def _format_percent(value: Any) -> str:
    """Format a numeric value as a percentage.

    Args:
        value: Numeric percentage value.

    Returns:
        str: Percentage text.
    """

    number = float(value or 0)
    if number.is_integer():
        return f"{int(number)}%"
    return f"{number:.1f}%"


def _result_distribution(record: dict[str, Any]) -> str:
    """Return one readable high/medium/low result text.

    Args:
        record: Dashboard record row.

    Returns:
        str: Result distribution text.
    """

    return (
        f"Alto {_format_percent(record.get('high_result', 0))}; "
        f"Medio {_format_percent(record.get('medium_result', 0))}; "
        f"Bajo {_format_percent(record.get('low_result', 0))}"
    )


def _support_resource(record: dict[str, Any]) -> str:
    """Return the support resource text with evidence fallback.

    Args:
        record: Dashboard record row.

    Returns:
        str: Support resource or evidence summary.
    """

    return record.get("support_resource") or record.get("evidence") or _evidence_files_text(record)


def _evidence_files_text(record: dict[str, Any]) -> str:
    """Return evidence filenames for a report row.

    Args:
        record: Dashboard record row.

    Returns:
        str: Human-readable evidence list.
    """

    files = _normalize_evidence_files(record.get("evidence_files"))
    if files:
        return "; ".join(str(file.get("original_filename") or "Evidencia sin nombre") for file in files)
    evidence = record.get("evidence")
    if evidence:
        return str(evidence)
    count = int(record.get("evidence_files_count") or 0)
    if count:
        return f"{count} archivo(s) de evidencia cargado(s)."
    return "No se registraron evidencias adjuntas."


def _normalize_evidence_files(raw_value: Any) -> list[dict[str, Any]]:
    """Normalize JSON evidence aggregates returned by PostgreSQL.

    Args:
        raw_value: JSONB aggregate, JSON string, list, or empty value.

    Returns:
        list[dict[str, Any]]: Evidence dictionaries.
    """

    if raw_value is None:
        return []
    if isinstance(raw_value, str):
        try:
            parsed = json.loads(raw_value)
        except json.JSONDecodeError:
            return []
        return parsed if isinstance(parsed, list) else []
    if isinstance(raw_value, list):
        return [item for item in raw_value if isinstance(item, dict)]
    return []
