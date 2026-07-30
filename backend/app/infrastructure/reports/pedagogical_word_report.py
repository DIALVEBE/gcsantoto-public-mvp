"""Word report generator for pedagogical and didactic strategy dashboards."""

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


CHART_COLORS = ["#003B73", "#D6A629", "#2E6F73", "#2563EB", "#6B7280"]


class DocxPedagogicalReportGenerator:
    """Builds DOCX pedagogical reports from dashboard aggregate data."""

    def __init__(self, template_path: Path | None = None) -> None:
        self.template_path = template_path or default_template_path()

    def build_word_report(self, dashboard: dict[str, Any]) -> bytes:
        """Render a Word report from pedagogical dashboard data.

        Args:
            dashboard: Aggregated pedagogical dashboard data.

        Returns:
            bytes: DOCX document content.
        """

        context = _build_report_context(dashboard)
        content = self._build_content_document(dashboard, context)
        document = apply_template_or_use_content(
            content,
            self.template_path,
            cover_title="ESTRATEGIAS PEDAGÓGICAS Y DIDÁCTICAS",
            cover_subtitle=_build_cover_subtitle(context),
        )
        return document_to_bytes(document)

    def _build_content_document(self, dashboard: dict[str, Any], context: dict[str, Any]) -> Document:
        """Build the report body inserted into the template.

        Args:
            dashboard: Aggregated pedagogical dashboard data.
            context: Human-readable report context.

        Returns:
            Document: Report body document.
        """

        document = Document()
        add_page_break(document)
        document.add_heading("SEGUIMIENTO A ESTRATEGIAS PEDAGÓGICAS Y DIDÁCTICAS", level=1)
        self._add_presentation(document)
        self._add_context_table(document, context)
        self._add_summary(document, dashboard.get("kpis", {}), dashboard.get("result_distribution", {}))
        self._add_strategy_table(document, dashboard.get("records", []))
        self._add_classroom_projects(document, dashboard.get("classroom_projects", []))

        result_chart = self._build_result_chart(dashboard.get("result_distribution", {}))
        if result_chart is not None:
            document.add_heading("RESULTADOS POR NIVEL DE DESEMPEÑO", level=2)
            document.add_paragraph("Gráfico 1. Distribución promedio de resultados reportados por los docentes.")
            document.add_picture(result_chart, width=Inches(5.8))

        strategy_chart = self._build_strategy_chart(dashboard.get("strategy_distribution", []))
        if strategy_chart is not None:
            document.add_heading("FRECUENCIA DE ESTRATEGIAS", level=2)
            document.add_paragraph("Gráfico 2. Estrategias pedagógicas y didácticas más reportadas.")
            document.add_picture(strategy_chart, width=Inches(5.8))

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
            "El seguimiento a las estrategias pedagógicas y didácticas permite reconocer las acciones "
            "implementadas por los docentes para favorecer el aprendizaje, la participación estudiantil "
            "y la apropiación de los resultados esperados en cada espacio académico."
        )
        document.add_paragraph(
            "Este informe consolida las estrategias registradas por grupo académico, la población "
            "alcanzada, los resultados obtenidos, los recursos de apoyo y los proyectos de aula "
            "reportados durante el periodo seleccionado."
        )
        document.add_heading("OBJETIVO", level=2)
        document.add_paragraph(
            "Presentar información organizada para que el programa académico pueda valorar el uso de "
            "estrategias pedagógicas y didácticas, identificar fortalezas y orientar acciones de mejora "
            "curricular."
        )
        document.add_heading("METODOLOGÍA", level=2)
        document.add_paragraph(
            "La información proviene de los registros activos cargados en la plataforma por los docentes "
            "o líderes autorizados. Los resultados se agrupan por programa, espacio académico y grupo, "
            "y se complementan con evidencias o recursos de apoyo asociados a cada registro."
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
                ["Registros de estrategias consolidados", kpis.get("records_count", 0)],
                ["Grupos académicos con seguimiento", kpis.get("groups_count", 0)],
                ["Docentes asociados", kpis.get("teachers_count", 0)],
                ["Espacios académicos reportados", kpis.get("subjects_count", 0)],
                ["Población alcanzada", kpis.get("population_count", 0)],
                ["Evidencias cargadas", kpis.get("evidence_count", 0)],
                ["Promedio de resultados altos", _format_percent(distribution.get("high", 0))],
                ["Promedio de resultados medios", _format_percent(distribution.get("medium", 0))],
                ["Promedio de resultados bajos", _format_percent(distribution.get("low", 0))],
            ],
            empty_message="No se encontraron indicadores para el seguimiento pedagógico.",
        )

    def _add_strategy_table(self, document: Document, records: list[dict[str, Any]]) -> None:
        """Add the institutional strategy table used by program reports.

        Args:
            document: Word document being built.
            records: Pedagogical dashboard rows.
        """

        document.add_heading("ESTRATEGIAS POR ESPACIO ACADÉMICO", level=2)
        rows = [
            [
                record.get("semester", ""),
                record.get("subject_name", ""),
                record.get("group_name", ""),
                _strategy_name(record),
                record.get("goal", ""),
                record.get("description", ""),
                record.get("population", 0),
                _record_results(record),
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
                "Estrategia",
                "Objetivo",
                "Descripción",
                "Población",
                "Resultados obtenidos",
                "Recursos de apoyo",
            ],
            rows,
            "No se encontraron estrategias pedagógicas para los filtros seleccionados.",
        )

    def _add_classroom_projects(self, document: Document, projects: list[dict[str, Any]]) -> None:
        """Add the classroom-project section used by institutional reports.

        Args:
            document: Word document being built.
            projects: Classroom project dashboard rows.
        """

        document.add_heading("PROYECTOS DE AULA", level=2)
        rows = [
            [
                project.get("semester", ""),
                project.get("subject_name", ""),
                project.get("group_name", ""),
                project.get("project", ""),
                project.get("implementation", ""),
                _project_results(project),
                _project_evidence(project),
            ]
            for project in projects
        ]
        add_institutional_table(
            document,
            [
                "Semestre",
                "Espacio académico",
                "Grupo",
                "Proyecto",
                "Implementación",
                "Resultados",
                "Evidencias",
            ],
            rows,
            "No se encontraron proyectos de aula para los filtros seleccionados.",
        )

    def _add_detailed_records(self, document: Document, records: list[dict[str, Any]]) -> None:
        """Add detailed pedagogical records grouped by academic space.

        Args:
            document: Word document being built.
            records: Pedagogical dashboard rows.
        """

        document.add_heading("DETALLE POR GRUPO Y DOCENTE", level=2)
        if not records:
            document.add_paragraph("No se encontraron registros pedagógicos para los filtros seleccionados.")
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
                    ["Estrategia", _strategy_name(record)],
                    ["Objetivo", record.get("goal", "")],
                    ["Descripción", record.get("description", "")],
                    ["Población alcanzada", record.get("population", 0)],
                    ["Resultados obtenidos", record.get("obtained_results", "")],
                    ["Resultados reportados", _result_distribution(record)],
                    ["Recurso de apoyo", record.get("support_resource", "")],
                    ["Evidencias entregadas", _evidence_files_text(record)],
                ],
                empty_message="No hay detalle registrado para este grupo.",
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
        axis.set_title("Distribución promedio de resultados pedagógicos")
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

    def _build_strategy_chart(self, rows: list[dict[str, Any]]) -> BytesIO | None:
        """Build a strategy frequency chart.

        Args:
            rows: Strategy distribution rows from the dashboard.

        Returns:
            BytesIO | None: PNG stream or None when no data exists.
        """

        if not rows:
            return None

        selected_rows = rows[:10]
        labels = [str(row.get("strategy_name", ""))[:42] for row in selected_rows]
        values = [int(row.get("total", 0) or 0) for row in selected_rows]
        if sum(values) == 0:
            return None

        fig, axis = plt.subplots(figsize=(8, 4.5))
        bars = axis.barh(labels, values, color=CHART_COLORS[0])
        axis.invert_yaxis()
        axis.set_xlabel("Registros")
        axis.set_title("Estrategias más reportadas")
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


def _build_report_context(dashboard: dict[str, Any]) -> dict[str, Any]:
    """Infer human-readable report context from dashboard data.

    Args:
        dashboard: Dashboard aggregate data.

    Returns:
        dict[str, Any]: Context values for cover and metadata tables.
    """

    records = dashboard.get("records", [])
    projects = dashboard.get("classroom_projects", [])
    first_record = records[0] if records else {}
    first_project = projects[0] if projects else {}
    context = dashboard.get("report_context", {})
    filters = dashboard.get("filters", {})
    return {
        "program_name": context.get("program_name") or first_record.get("program_name") or first_project.get("program_name"),
        "faculty_name": context.get("faculty_name") or first_record.get("faculty_name"),
        "division_name": context.get("division_name") or first_record.get("division_name"),
        "headquarter_name": context.get("headquarter_name") or first_record.get("headquarter_name"),
        "year": context.get("year") or first_record.get("year") or first_project.get("year") or filters.get("year"),
        "period": context.get("period") or first_record.get("period") or first_project.get("period") or filters.get("period"),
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


def _strategy_name(record: dict[str, Any]) -> str:
    """Return the display name for the selected strategy.

    Args:
        record: Pedagogical dashboard row.

    Returns:
        str: Strategy name with custom detail when available.
    """

    name = str(record.get("strategy_names") or record.get("strategy_name") or "Estrategia")
    detail = record.get("other_strategy_detail")
    if detail:
        return f"{name}: {detail}"
    return name


def _record_results(record: dict[str, Any]) -> str:
    """Return qualitative results or the percentage distribution.

    Args:
        record: Pedagogical dashboard row.

    Returns:
        str: Results text.
    """

    if record.get("obtained_results"):
        return str(record["obtained_results"])
    return _result_distribution(record)


def _result_distribution(record: dict[str, Any]) -> str:
    """Return high, medium, and low result percentages.

    Args:
        record: Pedagogical dashboard row.

    Returns:
        str: Formatted percentage distribution.
    """

    return (
        f"Alto {_format_percent(record.get('high_result', 0))}; "
        f"Medio {_format_percent(record.get('medium_result', 0))}; "
        f"Bajo {_format_percent(record.get('low_result', 0))}"
    )


def _support_resource(record: dict[str, Any]) -> str:
    """Return the best available support resource text for a record.

    Args:
        record: Pedagogical dashboard row.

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
        record: Pedagogical or classroom project dashboard row.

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


def _project_results(project: dict[str, Any]) -> str:
    """Return high, medium, and low result percentages for a project.

    Args:
        project: Classroom project dashboard row.

    Returns:
        str: Formatted percentage distribution.
    """

    return (
        f"Alto {_format_percent(project.get('high_result', 0))}; "
        f"Medio {_format_percent(project.get('medium_result', 0))}; "
        f"Bajo {_format_percent(project.get('low_result', 0))}"
    )


def _project_evidence(project: dict[str, Any]) -> str:
    """Return the best available evidence summary for a classroom project.

    Args:
        project: Classroom project dashboard row.

    Returns:
        str: Evidence text.
    """

    return _evidence_files_text(project)
