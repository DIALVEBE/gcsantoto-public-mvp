"""Word report generator for institutional Syllabus follow-up reports."""

from collections import Counter
from io import BytesIO
from pathlib import Path
from re import split
from statistics import mean
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.figure import Figure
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


CHART_COLORS = ["#003B73", "#0A4F8F", "#D6A629", "#2E6F73", "#6B7280", "#2563EB"]


class DocxSyllabusReportGenerator:
    """Builds institutional DOCX reports from Syllabus dashboard data.

    Args:
        template_path: Optional DOCX template path. When omitted, the generator
            looks for `backend/templates/Informes-Santoto-30.docx`.
    """

    def __init__(self, template_path: Path | None = None) -> None:
        self.template_path = template_path or default_template_path()

    def build_word_report(self, dashboard: dict[str, Any]) -> bytes:
        """Render a Word report from dashboard data.

        Args:
            dashboard: Aggregated KPI, chart, and qualitative report data.

        Returns:
            bytes: DOCX document content.
        """

        context = _build_report_context(dashboard)
        content = self._build_content_document(dashboard, context)
        document = apply_template_or_use_content(
            content,
            self.template_path,
            cover_title="INFORME DE SEGUIMIENTO A SYLLABUS",
            cover_subtitle=_build_cover_subtitle(context),
        )
        return document_to_bytes(document)

    def _build_content_document(self, dashboard: dict[str, Any], context: dict[str, Any] | None = None) -> Document:
        """Build the report content inserted between the template covers.

        Args:
            dashboard: Aggregated KPI, chart, and qualitative report data.
            context: Optional precomputed human-readable report context.

        Returns:
            Document: DOCX document containing only the report body.
        """

        document = Document()
        add_page_break(document)
        document.add_heading("INFORME DE SEGUIMIENTO A SYLLABUS", level=1)

        tracking_report = dashboard.get("tracking_report", {})
        context = context or _build_report_context(dashboard)
        self._add_presentation(document)
        self._add_context_table(document, context)
        self._add_institutional_participation(document, dashboard, tracking_report, context)
        self._add_subject_follow_up(document, tracking_report)
        self._add_student_survey_results(document, dashboard)
        self._add_recommendations(document, dashboard, tracking_report)

        add_page_break(document)
        apply_institutional_report_format(document)
        return document

    def _add_presentation(self, document: Document) -> None:
        """Add a narrative institutional presentation section.

        Args:
            document: Word document being built.
        """

        document.add_heading("PRESENTACIÓN", level=2)
        document.add_paragraph(
            "El seguimiento a Syllabus permite revisar el desarrollo de los espacios "
            "académicos frente a lo planeado en el microcurrículo, la trazabilidad de "
            "las actividades formativas y el cumplimiento de los contenidos durante "
            "el periodo académico."
        )
        document.add_paragraph(
            "Este informe consolida la información registrada por el programa y, "
            "cuando existe aplicación de encuesta, las respuestas entregadas por los "
            "estudiantes. La lectura se organiza por participación institucional, "
            "aplicación del instrumento, resultados por espacio académico y análisis "
            "cualitativo."
        )
        document.add_heading("OBJETIVO", level=2)
        document.add_paragraph(
            "Presentar de manera clara el avance del seguimiento a Syllabus para "
            "apoyar las decisiones del Comité Curricular, identificar fortalezas y "
            "definir acciones de mejora sobre el desarrollo microcurricular."
        )
        document.add_heading("METODOLOGÍA", level=2)
        document.add_paragraph(
            "La información se toma de los registros activos del sistema: bitácora "
            "semestral de seguimiento al syllabus, observaciones "
            "estructurales sobre aplicación del instrumento, reporte cualitativo por "
            "espacio académico y resultados de encuesta estudiantil cuando aplique."
        )

    def _add_context_table(self, document: Document, context: dict[str, Any]) -> None:
        """Add general report metadata.

        Args:
            document: Word document being built.
            context: Human-readable report context inferred from dashboard rows.
        """

        document.add_heading("INFORMACIÓN GENERAL DEL REPORTE", level=2)
        rows = [
            ["Programa académico", context.get("program_name") or "No especificado"],
            ["Facultad", context.get("faculty_name") or "No especificada"],
            ["División", context.get("division_name") or "No especificada"],
            ["Periodo académico", _format_period(context.get("year"), context.get("period"))],
            ["Fuente principal", context.get("source") or "Registros de seguimiento a Syllabus"],
        ]
        add_institutional_table(
            document,
            headers=["Campo", "Información"],
            rows=rows,
            empty_message="No hay información general registrada para el reporte.",
        )

    def _add_institutional_participation(
        self,
        document: Document,
        dashboard: dict[str, Any],
        tracking_report: dict[str, Any],
        context: dict[str, Any],
    ) -> None:
        """Add the institutional participation and application section.

        Args:
            document: Word document being built.
            dashboard: Dashboard data with survey KPIs.
            tracking_report: Syllabus tracking report rows and KPIs.
            context: Human-readable report context.
        """

        document.add_heading("1. PARTICIPACIÓN Y CUMPLIMIENTO INSTITUCIONAL", level=2)
        document.add_paragraph(
            "La siguiente tabla resume el avance del seguimiento a Syllabus con "
            "indicadores expresados en lenguaje académico. Estos valores ayudan a "
            "identificar la cobertura del instrumento y la trazabilidad registrada "
            "durante el periodo."
        )

        kpis = dashboard.get("kpis", {})
        tracking_kpis = tracking_report.get("tracking_kpis", {})
        rows = [
            ["Espacios académicos activos del programa", kpis.get("active_subjects_count", 0)],
            ["Espacios con instrumento aplicado", tracking_kpis.get("applied_subjects_count", 0)],
            ["Espacios sin aplicación del instrumento", tracking_kpis.get("not_applied_subjects_count", 0)],
            ["Registros de bitácora revisados", tracking_kpis.get("weekly_rows_count", 0)],
            ["Promedio de cumplimiento registrado", _format_percent(tracking_kpis.get("average_compliance", 0))],
            ["Estudiantes que diligenciaron encuesta", kpis.get("students_answered", 0)],
            ["Responsables académicos asociados", kpis.get("teachers_count", 0)],
        ]
        add_institutional_table(
            document,
            headers=["Indicador", "Resultado"],
            rows=rows,
            empty_message="No se encontraron indicadores para el seguimiento.",
        )

        self._add_application_summary(document, tracking_report, context)

    def _add_application_summary(
        self,
        document: Document,
        tracking_report: dict[str, Any],
        context: dict[str, Any],
    ) -> None:
        """Add applied and non-applied academic-space summary.

        Args:
            document: Word document being built.
            tracking_report: Syllabus tracking data.
            context: Human-readable report context.
        """

        structural_rows = tracking_report.get("structural_observations", [])
        if not structural_rows:
            document.add_paragraph(
                "No se han registrado observaciones estructurales de aplicación "
                "del instrumento para los espacios académicos del programa."
            )
            return

        applied = [row for row in structural_rows if row.get("instrument_applied")]
        not_applied = [row for row in structural_rows if not row.get("instrument_applied")]
        total = len(structural_rows)
        compliance = round((len(applied) / total) * 100, 2) if total else 0

        document.add_heading("1.1. APLICACIÓN DEL INSTRUMENTO", level=3)
        add_institutional_table(
            document,
            headers=["Concepto", "Resultado"],
            rows=[
                ["Programa académico", context.get("program_name") or "No especificado"],
                ["Seguimiento", "Syllabus"],
                ["No. total de espacios académicos revisados", total],
                ["Aplicaron el instrumento", len(applied)],
                ["No aplicaron el instrumento", len(not_applied)],
                ["Porcentaje de cumplimiento", _format_percent(compliance)],
            ],
            empty_message="No se encontró información de aplicación del instrumento.",
        )

        add_institutional_table(
            document,
            headers=[
                "Semestre",
                "Espacio académico",
                "Créditos",
                "Instrumento aplicado",
                "Ofertado",
                "Cohorte activa",
                "Observación estructural",
            ],
            rows=[
                [
                    row.get("semester", ""),
                    row.get("subject_name", ""),
                    row.get("credits", ""),
                    _yes_no(row.get("instrument_applied")),
                    _yes_no(row.get("offered_in_period")),
                    _yes_no(row.get("cohort_active")),
                    row.get("observation") or "",
                ]
                for row in structural_rows
            ],
            empty_message="No se encontraron espacios académicos para listar.",
        )

    def _add_subject_follow_up(self, document: Document, tracking_report: dict[str, Any]) -> None:
        """Add detailed follow-up sections for each academic space and group.

        Args:
            document: Word document being built.
            tracking_report: Weekly, qualitative, and structural Syllabus data.
        """

        weekly_rows = tracking_report.get("weekly_tracking", [])
        qualitative_rows = tracking_report.get("subject_qualitative", [])
        if not weekly_rows:
            document.add_heading("2. RESULTADOS POR ESPACIO ACADÉMICO", level=2)
            document.add_paragraph(
                "No se han registrado bitácoras semestrales del syllabus "
                "para generar gráficas por espacio académico."
            )
            return

        document.add_heading("2. RESULTADOS POR ESPACIO ACADÉMICO", level=2)
        qualitative_by_group = {int(row.get("group_id") or 0): row for row in qualitative_rows}
        current_semester: Any = None
        for rows in _group_weekly_rows(weekly_rows):
            first = rows[0]
            semester = first.get("semester")
            if semester != current_semester:
                current_semester = semester
                document.add_heading(f"Semestre {semester or 'sin semestre'}", level=3)

            self._add_subject_information(document, first)
            self._add_subject_charts(document, rows)
            self._add_subject_analysis(document, rows)
            self._add_subject_qualitative(document, qualitative_by_group.get(int(first.get("group_id") or 0)))

    def _add_subject_information(self, document: Document, row: dict[str, Any]) -> None:
        """Add academic-space identification table.

        Args:
            document: Word document being built.
            row: First semester tracking row for a subject/group.
        """

        document.add_heading("Información del espacio académico", level=4)
        add_institutional_table(
            document,
            headers=["Campo", "Información"],
            rows=[
                ["Semestre", row.get("semester", "")],
                ["Espacio académico", row.get("subject_name", "")],
                ["Grupo", row.get("group_name", "")],
                ["Número de créditos", row.get("credits", "")],
                ["Responsable académico", row.get("teacher_name", "")],
            ],
            empty_message="No hay información del espacio académico.",
        )

    def _add_subject_charts(self, document: Document, rows: list[dict[str, Any]]) -> None:
        """Add institutional charts for one academic-space group.

        Args:
            document: Word document being built.
            rows: Semester tracking rows for a subject/group.
        """

        document.add_heading("Resultados del instrumento aplicado", level=4)
        charts = [
            (
                "Gráfico 1. Porcentaje de cumplimiento, diligenciamiento del formato por grupo",
                _build_group_compliance_chart(rows),
            ),
            (
                "Gráfico 2. Porcentaje de cumplimiento semestral del syllabus",
                _build_week_compliance_chart(rows),
            ),
            (
                "Gráfico 3. Estrategias y actividades previstas o ajustadas en el syllabus",
                _build_frequency_chart(
                    _tokenize_text_values(rows, "strategies_used"),
                    "Estrategias del syllabus",
                    "Frecuencia",
                    "#003B73",
                ),
            ),
            (
                "Gráfico 4. Entregables asociados al syllabus",
                _build_frequency_chart(
                    _tokenize_text_values(rows, "deliverables"),
                    "Entregables",
                    "Frecuencia",
                    "#2E6F73",
                ),
            ),
        ]
        for caption, chart in charts:
            document.add_paragraph(caption)
            if chart is None:
                document.add_paragraph("No hay datos suficientes para generar esta gráfica.")
                continue
            document.add_picture(chart, width=Inches(6.1))

    def _add_subject_analysis(self, document: Document, rows: list[dict[str, Any]]) -> None:
        """Add an automatic readable analysis for one subject/group.

        Args:
            document: Word document being built.
            rows: Semester tracking rows for a subject/group.
        """

        document.add_heading("Análisis", level=4)
        subject_name = rows[0].get("subject_name") or "el espacio académico"
        values = [float(row.get("compliance_percentage") or 0) for row in rows]
        average = round(mean(values), 2) if values else 0
        level = _compliance_level(average)
        document.add_paragraph(
            f"Los registros de seguimiento para {subject_name} muestran un "
            f"cumplimiento promedio de {_format_percent(average)}, considerado "
            f"{level} para el periodo revisado."
        )

        lowest_rows = sorted(rows, key=lambda item: float(item.get("compliance_percentage") or 0))[:3]
        if lowest_rows:
            periods = ", ".join(_format_tracking_period(item) for item in lowest_rows)
            document.add_paragraph(
                "Los periodos con menor cumplimiento registrado fueron: "
                f"{periods}. Estos registros pueden revisarse para identificar "
                "causas asociadas a planeación, registro o desarrollo de actividades."
            )

        strategies = Counter(_tokenize_text_values(rows, "strategies_used"))
        deliverables = Counter(_tokenize_text_values(rows, "deliverables"))
        if strategies:
            document.add_paragraph(
                "Las estrategias o actividades más frecuentes fueron: "
                f"{_format_top_items(strategies)}."
            )
        if deliverables:
            document.add_paragraph(
                "Los entregables más recurrentes fueron: "
                f"{_format_top_items(deliverables)}."
            )

    def _add_subject_qualitative(self, document: Document, qualitative: dict[str, Any] | None) -> None:
        """Add SWOT qualitative analysis for one group.

        Args:
            document: Word document being built.
            qualitative: Optional qualitative row for the group.
        """

        document.add_heading("Reporte cualitativo", level=4)
        if not qualitative:
            document.add_paragraph("No se ha registrado reporte cualitativo para este grupo.")
            return
        add_institutional_table(
            document,
            headers=["Característica", "Descripción"],
            rows=[
                ["Fortalezas", qualitative.get("strengths") or ""],
                ["Debilidades", qualitative.get("weaknesses") or ""],
                ["Oportunidades", qualitative.get("opportunities") or ""],
                ["Amenazas", qualitative.get("threats") or ""],
            ],
            empty_message="No hay reporte cualitativo registrado.",
        )

    def _add_student_survey_results(self, document: Document, dashboard: dict[str, Any]) -> None:
        """Add student survey results as a complementary section.

        Args:
            document: Word document being built.
            dashboard: Dashboard data with survey answer rows and analysis.
        """

        bars = dashboard.get("stacked_bars", [])
        qualitative_reports = dashboard.get("qualitative_reports", [])
        if not bars and not qualitative_reports:
            return

        document.add_heading("3. RESULTADOS DE ENCUESTA A ESTUDIANTES", level=2)
        document.add_paragraph(
            "Esta sección presenta la frecuencia de respuestas registradas por "
            "los estudiantes. Se incluye como evidencia complementaria del "
            "seguimiento a Syllabus."
        )
        chart = _build_survey_answer_chart(bars)
        if chart is not None:
            document.add_paragraph("Gráfico 5. Frecuencia de respuestas por pregunta")
            document.add_picture(chart, width=Inches(6.4))

        answer_rows = dashboard.get("answer_counts", [])
        if answer_rows:
            add_institutional_table(
                document,
                headers=["Categoría", "Pregunta", "Respuesta", "Frecuencia"],
                rows=[
                    [
                        row.get("category_name", ""),
                        _short_text(row.get("question", ""), 90),
                        row.get("answer", ""),
                        row.get("total", 0),
                    ]
                    for row in answer_rows
                ],
                empty_message="No hay respuestas de encuesta para listar.",
            )

        self._add_group_analysis(document, qualitative_reports)

    def _add_group_analysis(self, document: Document, qualitative_reports: list[dict[str, Any]]) -> None:
        """Add group-level qualitative analysis for student survey results.

        Args:
            document: Word document being built.
            qualitative_reports: Analysis rows by group.
        """

        if not qualitative_reports:
            document.add_paragraph("No se ha registrado análisis cualitativo de encuesta.")
            return

        document.add_heading("Análisis cualitativo de encuesta", level=3)
        for item in qualitative_reports:
            title = f"{item.get('subject_name', 'Espacio académico')} - Grupo {item.get('group_name', '')}"
            document.add_heading(title, level=4)
            document.add_paragraph(f"Responsable académico: {item.get('teacher_name', '')}")
            document.add_paragraph(item.get("analysis") or "Sin análisis registrado.")
            comments = item.get("student_comments")
            if comments:
                document.add_paragraph(f"Comentarios de estudiantes: {comments}")

    def _add_recommendations(
        self,
        document: Document,
        dashboard: dict[str, Any],
        tracking_report: dict[str, Any],
    ) -> None:
        """Add a concise conclusions and improvement-actions section.

        Args:
            document: Word document being built.
            dashboard: Dashboard data.
            tracking_report: Syllabus tracking report data.
        """

        document.add_heading("4. CONCLUSIONES Y ACCIONES DE MEJORA", level=2)
        tracking_kpis = tracking_report.get("tracking_kpis", {})
        average = float(tracking_kpis.get("average_compliance") or 0)
        not_applied = int(tracking_kpis.get("not_applied_subjects_count") or 0)
        students = int(dashboard.get("kpis", {}).get("students_answered") or 0)

        paragraphs = [
            "Mantener el seguimiento periódico a Syllabus permite fortalecer la "
            "trazabilidad del desarrollo microcurricular y facilita la toma de "
            "decisiones en el Comité Curricular.",
        ]
        if average:
            paragraphs.append(
                f"El cumplimiento promedio registrado fue de {_format_percent(average)}. "
                "Se recomienda revisar los espacios académicos con menor registro "
                "para definir acciones preventivas en el siguiente periodo."
            )
        if not_applied:
            paragraphs.append(
                f"Se identificaron {not_applied} espacios académicos sin aplicación "
                "del instrumento. Es conveniente documentar si la causa corresponde "
                "a no oferta, cohorte inactiva u otra observación estructural."
            )
        if students:
            paragraphs.append(
                f"La encuesta estudiantil cuenta con {students} estudiantes "
                "participantes. Sus resultados deben leerse junto con la bitácora "
                "seguimiento del syllabus y el reporte cualitativo del programa."
            )

        for paragraph in paragraphs:
            document.add_paragraph(paragraph)


def _build_report_context(dashboard: dict[str, Any]) -> dict[str, Any]:
    """Infer report context from dashboard filters and report rows.

    Args:
        dashboard: Aggregated dashboard and report data.

    Returns:
        dict[str, Any]: Human-readable context values when available.
    """

    filters = dashboard.get("filters", {})
    dashboard_context = dashboard.get("report_context", {})
    tracking_report = dashboard.get("tracking_report", {})
    candidate_rows = (
        tracking_report.get("weekly_tracking", [])
        + tracking_report.get("structural_observations", [])
        + tracking_report.get("subject_qualitative", [])
        + dashboard.get("qualitative_reports", [])
    )
    context: dict[str, Any] = {
        "year": dashboard_context.get("year") or filters.get("year"),
        "period": dashboard_context.get("period") or filters.get("period"),
        "program_name": dashboard_context.get("program_name"),
        "faculty_name": dashboard_context.get("faculty_name"),
        "division_name": dashboard_context.get("division_name"),
        "source": "Bitácora de seguimiento y encuesta estudiantil",
    }
    for row in candidate_rows:
        for key in ["program_name", "faculty_name", "division_name", "year", "period"]:
            value = row.get(key)
            if value and not context.get(key):
                context[key] = value
    return context


def _build_cover_subtitle(context: dict[str, Any]) -> str:
    """Build a concise opening-cover subtitle.

    Args:
        context: Human-readable report context.

    Returns:
        str: Cover subtitle with program and academic period when available.
    """

    parts = []
    program_name = context.get("program_name")
    if program_name:
        parts.append(str(program_name))
    period = _format_period(context.get("year"), context.get("period"))
    if period != "No especificado":
        parts.append(period)
    return " | ".join(parts) if parts else "Seguimiento a Syllabus"


def _group_weekly_rows(rows: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    """Group semester tracking rows by subject and group.

    Args:
        rows: Semester tracking rows.

    Returns:
        list[list[dict[str, Any]]]: Rows grouped and sorted for report output.
    """

    grouped: dict[tuple[int, int], list[dict[str, Any]]] = {}
    for row in rows:
        key = (int(row.get("subject_id") or 0), int(row.get("group_id") or 0))
        grouped.setdefault(key, []).append(row)
    return [
        sorted(group, key=lambda item: (int(item.get("week_number") or 0), int(item.get("week_end_number") or 0)))
        for group in sorted(
            grouped.values(),
            key=lambda group: (
                int(group[0].get("semester") or 0),
                str(group[0].get("subject_name") or ""),
                str(group[0].get("group_name") or ""),
            ),
        )
    ]


def _build_group_compliance_chart(rows: list[dict[str, Any]]) -> BytesIO | None:
    """Build a visible bar chart with average compliance by group.

    Args:
        rows: Semester tracking rows for one subject/group.

    Returns:
        BytesIO | None: PNG image stream or None when there is no data.
    """

    if not rows:
        return None
    group_name = str(rows[0].get("group_name") or "Grupo")
    value = round(mean(float(row.get("compliance_percentage") or 0) for row in rows), 2)
    return _build_percent_bar_chart([group_name], [value], "Cumplimiento por grupo")


def _build_week_compliance_chart(rows: list[dict[str, Any]]) -> BytesIO | None:
    """Build a chart with semester compliance.

    Args:
        rows: Semester tracking rows for one subject/group.

    Returns:
        BytesIO | None: PNG image stream or None when there is no data.
    """

    if not rows:
        return None
    labels = [_format_tracking_period(row) for row in rows]
    values = [float(row.get("compliance_percentage") or 0) for row in rows]
    return _build_percent_bar_chart(labels, values, "Cumplimiento semestral")


def _build_percent_bar_chart(labels: list[str], values: list[float], title: str) -> BytesIO | None:
    """Build a percentage bar chart with readable labels.

    Args:
        labels: Bar labels.
        values: Percentage values.
        title: Chart title.

    Returns:
        BytesIO | None: PNG image stream.
    """

    if not labels:
        return None
    fig_height = max(2.6, len(labels) * 0.45)
    fig, axis = plt.subplots(figsize=(8.5, fig_height), facecolor="white")
    bars = axis.barh(labels, values, color="#003B73")
    axis.set_xlim(0, 100)
    axis.set_xlabel("Porcentaje de cumplimiento")
    axis.set_title(title)
    axis.grid(axis="x", alpha=0.25)
    axis.bar_label(bars, labels=[_format_percent(value) for value in values], padding=4)
    axis.invert_yaxis()
    return _figure_to_stream(fig)


def _build_frequency_chart(values: list[str], title: str, xlabel: str, color: str) -> BytesIO | None:
    """Build a horizontal frequency chart.

    Args:
        values: Raw categorical values.
        title: Chart title.
        xlabel: X-axis label.
        color: Bar color.

    Returns:
        BytesIO | None: PNG image stream or None when empty.
    """

    counter = Counter(values)
    if not counter:
        return None
    most_common = counter.most_common(10)
    labels = [_short_text(label, 42) for label, _ in most_common]
    counts = [count for _, count in most_common]
    fig_height = max(2.8, len(labels) * 0.48)
    fig, axis = plt.subplots(figsize=(8.5, fig_height), facecolor="white")
    bars = axis.barh(labels, counts, color=color)
    axis.set_xlabel(xlabel)
    axis.set_title(title)
    axis.grid(axis="x", alpha=0.25)
    axis.bar_label(bars, padding=4)
    axis.invert_yaxis()
    return _figure_to_stream(fig)


def _build_survey_answer_chart(bars: list[dict[str, Any]]) -> BytesIO | None:
    """Build a stacked bar chart for student survey answers.

    Args:
        bars: Dashboard stacked-bar rows grouped by question.

    Returns:
        BytesIO | None: PNG image stream, or None when there is no data.
    """

    if not bars:
        return None
    labels = [_short_text(str(bar.get("question") or f"Pregunta {index + 1}"), 58) for index, bar in enumerate(bars)]
    answer_keys = sorted({answer for bar in bars for answer in bar.get("answers", {}).keys()})
    left = [0] * len(bars)
    fig_height = max(3.4, len(bars) * 0.55)
    fig, axis = plt.subplots(figsize=(9.2, fig_height), facecolor="white")
    for index, answer in enumerate(answer_keys):
        values = [int(bar.get("answers", {}).get(answer, 0)) for bar in bars]
        axis.barh(labels, values, left=left, label=answer, color=CHART_COLORS[index % len(CHART_COLORS)])
        left = [current + value for current, value in zip(left, values)]
    axis.set_xlabel("Frecuencia de respuestas")
    axis.set_title("Frecuencia de respuestas por pregunta")
    axis.grid(axis="x", alpha=0.25)
    axis.legend(loc="lower center", bbox_to_anchor=(0.5, -0.28), ncol=min(4, max(1, len(answer_keys))))
    axis.invert_yaxis()
    return _figure_to_stream(fig)


def _figure_to_stream(fig: Figure) -> BytesIO:
    """Serialize a matplotlib figure as a DOCX-ready PNG stream.

    Args:
        fig: Matplotlib figure.

    Returns:
        BytesIO: PNG image stream.
    """

    fig.tight_layout()
    image = BytesIO()
    fig.savefig(image, format="png", dpi=180, bbox_inches="tight")
    plt.close(fig)
    image.seek(0)
    return image


def _tokenize_text_values(rows: list[dict[str, Any]], key: str) -> list[str]:
    """Split free-text report fields into reusable frequency values.

    Args:
        rows: Report rows.
        key: Text field to split.

    Returns:
        list[str]: Cleaned values.
    """

    tokens: list[str] = []
    for row in rows:
        value = str(row.get(key) or "").strip()
        if not value:
            continue
        for token in split(r"[,;|\n\r]+", value):
            clean_token = " ".join(token.strip(" .:-").split())
            if clean_token:
                tokens.append(clean_token)
    return tokens


def _format_top_items(counter: Counter[str]) -> str:
    """Format top counter values for narrative report analysis.

    Args:
        counter: Frequency counter.

    Returns:
        str: Human-readable top values.
    """

    return ", ".join(f"{label} ({count})" for label, count in counter.most_common(3))


def _format_tracking_period(item: dict[str, Any]) -> str:
    """Format a semester tracking row for report tables and charts.

    Args:
        item: Semester tracking row returned by the repository.

    Returns:
        str: Human-readable academic period label.
    """

    return _format_period(item.get("year"), item.get("period"))


def _format_period(year: Any, period: Any) -> str:
    """Format the academic period.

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
        value: Number-like value.

    Returns:
        str: Percentage label.
    """

    try:
        numeric = float(value)
    except (TypeError, ValueError):
        numeric = 0
    if numeric.is_integer():
        return f"{int(numeric)}%"
    return f"{numeric:.2f}%"


def _compliance_level(value: float) -> str:
    """Return a qualitative level for a compliance percentage.

    Args:
        value: Compliance percentage.

    Returns:
        str: Qualitative level.
    """

    if value >= 80:
        return "alto"
    if value >= 60:
        return "moderado"
    return "bajo"


def _yes_no(value: Any) -> str:
    """Format boolean-like values as institutional SI/NO labels.

    Args:
        value: Boolean-like value.

    Returns:
        str: SI or NO.
    """

    return "SI" if bool(value) else "NO"


def _short_text(value: Any, max_length: int) -> str:
    """Shorten long labels without making charts unreadable.

    Args:
        value: Text value.
        max_length: Maximum output length.

    Returns:
        str: Shortened text.
    """

    text = " ".join(str(value or "").split())
    if len(text) <= max_length:
        return text
    return f"{text[: max_length - 3]}..."
