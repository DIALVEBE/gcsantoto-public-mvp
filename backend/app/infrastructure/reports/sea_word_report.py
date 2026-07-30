"""Word report generator for SEA route reports."""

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


CHART_COLORS = ["#003B73", "#D6A629", "#2E6F73", "#2563EB", "#6B7280"]
MOMENT_LABELS = {
    "entry": "Inicio / Ingreso",
    "permanence": "Permanencia",
    "graduation": "Egreso",
}
STATUS_LABELS = {
    "completed": "Completada",
    "in_progress": "En proceso",
    "pending": "Pendiente",
}


class DocxSeaReportGenerator:
    """Builds DOCX SEA reports from one stored SEA route report."""

    def __init__(self, template_path: Path | None = None) -> None:
        self.template_path = template_path or default_template_path()

    def build_word_report(self, dashboard: dict[str, Any]) -> bytes:
        """Render a Word report from SEA route report data.

        Args:
            dashboard: SEA report data with header, moments, actions, and evidence.

        Returns:
            bytes: DOCX document content.
        """

        report = dashboard.get("report", {})
        content = self._build_content_document(dashboard)
        document = apply_template_or_use_content(
            content,
            self.template_path,
            cover_title="RUTA SEA",
            cover_subtitle=_build_cover_subtitle(report),
        )
        return document_to_bytes(document)

    def _build_content_document(self, dashboard: dict[str, Any]) -> Document:
        """Build the report body inserted into the institutional template.

        Args:
            dashboard: SEA report data with nested sections.

        Returns:
            Document: Report body document.
        """

        document = Document()
        report = dashboard.get("report", {})
        moment_entries = dashboard.get("moment_entries", [])
        improvement_actions = dashboard.get("improvement_actions", [])
        evidence_files = dashboard.get("evidence_files", [])

        add_page_break(document)
        document.add_heading("SEGUIMIENTO A LA RUTA SEA", level=1)
        self._add_presentation(document)
        self._add_context_table(document, report)
        self._add_summary(document, report, moment_entries, improvement_actions, evidence_files)
        self._add_sea_test_section(document, report)
        self._add_moment_indicators(document, moment_entries, report.get("program_level"))
        self._add_learning_moment_evaluation(document, moment_entries)
        self._add_improvement_plan(document, improvement_actions)
        self._add_metaevaluation_follow_up(document, report, improvement_actions, evidence_files)

        moment_chart = self._build_moment_chart(moment_entries)
        if moment_chart is not None:
            document.add_heading("DISTRIBUCIÓN DE REGISTROS POR MOMENTO", level=2)
            document.add_paragraph("Gráfico 1. Registros consolidados por momento SEA.")
            document.add_picture(moment_chart, width=Inches(5.8))

        status_chart = self._build_status_chart(improvement_actions)
        if status_chart is not None:
            document.add_heading("ESTADO DEL PLAN DE MEJORAMIENTO", level=2)
            document.add_paragraph("Gráfico 2. Estado de las acciones de mejora registradas.")
            document.add_picture(status_chart, width=Inches(5.8))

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
            "El Seguimiento a la Ruta SEA consolida la información del Sistema de Evaluación de los "
            "Aprendizajes por programa académico. El informe permite evidenciar la aplicación de "
            "instrumentos, los resultados obtenidos en los momentos de formación y las acciones de "
            "mejoramiento definidas a partir del análisis curricular."
        )
        document.add_heading("OBJETIVO", level=2)
        document.add_paragraph(
            "Presentar los indicadores, resultados, análisis y planes de mejoramiento asociados a los "
            "momentos de ingreso, permanencia y egreso, o ingreso y egreso para posgrados, con el fin "
            "de fortalecer la trazabilidad y la toma de decisiones académicas."
        )
        document.add_heading("METODOLOGÍA", level=2)
        document.add_paragraph(
            "La información se estructura a partir del formato institucional SEA 2026. Cada registro se "
            "agrupa por momento, competencia o habilidad evaluada, instrumento, indicador, resultado y "
            "evidencia. Las acciones de mejora se presentan con responsables, metas, indicadores y estado "
            "de avance."
        )

    def _add_context_table(self, document: Document, report: dict[str, Any]) -> None:
        """Add SEA report identification metadata.

        Args:
            document: Word document being built.
            report: SEA report header row.
        """

        document.add_heading("IDENTIFICACIÓN DEL PROGRAMA", level=2)
        add_institutional_table(
            document,
            headers=["Campo", "Información"],
            rows=[
                ["Programa académico", report.get("program_name") or "No especificado"],
                ["Nivel", report.get("program_level") or "No especificado"],
                ["Periodo académico", report.get("academic_period") or _format_period(report.get("year"), report.get("period"))],
                ["Fecha de informe", report.get("report_date") or "No especificada"],
                ["Responsable SEA", report.get("responsible_name") or "No especificado"],
                ["Facultad", report.get("faculty_name") or "No especificada"],
                ["División", report.get("division_name") or "No especificada"],
                ["Sede o seccional", report.get("headquarter_name") or "No especificada"],
                ["Acta Comité Curricular", report.get("curriculum_committee_act_url") or "No registrada"],
            ],
            empty_message="No hay información de identificación registrada.",
        )

    def _add_summary(
        self,
        document: Document,
        report: dict[str, Any],
        moment_entries: list[dict[str, Any]],
        improvement_actions: list[dict[str, Any]],
        evidence_files: list[dict[str, Any]],
    ) -> None:
        """Add high-level SEA report indicators.

        Args:
            document: Word document being built.
            report: SEA report header row.
            moment_entries: SEA moment rows.
            improvement_actions: Improvement and metaevaluation rows.
            evidence_files: Evidence metadata rows.
        """

        document.add_heading("RESUMEN DEL SEGUIMIENTO", level=2)
        add_institutional_table(
            document,
            headers=["Indicador", "Resultado"],
            rows=[
                ["Momentos registrados", len({_moment_label(row.get("moment_type")) for row in moment_entries})],
                ["Filas de indicadores y evaluación", len(moment_entries)],
                ["Acciones de mejoramiento", len(improvement_actions)],
                ["Acciones completadas", _count_status(improvement_actions, "completed")],
                ["Acciones en proceso", _count_status(improvement_actions, "in_progress")],
                ["Evidencias cargadas", len(evidence_files)],
                ["Banco de preguntas SEA asociado", report.get("sea_test_question_bank_id") or "No asociado"],
                ["Prueba o encuesta SEA publicada", report.get("sea_test_survey_id") or "No asociada"],
            ],
            empty_message="No hay indicadores disponibles para el seguimiento SEA.",
        )

    def _add_sea_test_section(self, document: Document, report: dict[str, Any]) -> None:
        """Add SEA test or questionnaire linkage information.

        Args:
            document: Word document being built.
            report: SEA report header row.
        """

        document.add_heading("PRUEBA SEA ASOCIADA", level=2)
        document.add_paragraph(
            "Cuando el programa aplica una prueba SEA tipo cuestionario o selección múltiple, la plataforma "
            "puede reutilizar los bancos de preguntas y encuestas institucionales. Esta sección resume la "
            "asociación registrada para el informe."
        )
        add_institutional_table(
            document,
            headers=["Elemento", "Valor registrado"],
            rows=[
                ["Banco de preguntas", report.get("sea_test_question_bank_id") or "No asociado"],
                ["Encuesta o prueba publicada", report.get("sea_test_survey_id") or "No asociada"],
            ],
            empty_message="No hay información de prueba SEA asociada.",
        )

    def _add_moment_indicators(
        self,
        document: Document,
        moment_entries: list[dict[str, Any]],
        program_level: str | None,
    ) -> None:
        """Add section 6.1 indicators by formation thirds or moments.

        Args:
            document: Word document being built.
            moment_entries: SEA moment rows.
            program_level: Pregrado or Posgrado.
        """

        document.add_heading("6.1 INDICADORES DE SEGUIMIENTO", level=2)
        document.add_paragraph(
            "Los indicadores consolidan instrumentos y resultados por momento de formación. En pregrado se "
            "consideran ingreso, permanencia y egreso; en posgrado se consideran ingreso y egreso."
        )
        if program_level == "Posgrado":
            document.add_paragraph("Para este reporte de posgrado, el momento de permanencia puede registrarse como no aplica.")
        rows = [
            [
                _moment_label(row.get("moment_type")),
                row.get("profile") or "No especificado",
                row.get("profile_skill") or "No especificada",
                row.get("instrument") or "No especificado",
                row.get("indicator_type") or "No especificado",
                _format_indicator_value(row),
                row.get("result") or "No registrado",
            ]
            for row in moment_entries
        ]
        add_institutional_table(
            document,
            headers=["Momento", "Perfil", "Habilidad o competencia", "Instrumento", "Tipo de indicador", "Valor", "Resultado"],
            rows=rows,
            empty_message="No se registraron indicadores SEA para este informe.",
        )

    def _add_learning_moment_evaluation(self, document: Document, moment_entries: list[dict[str, Any]]) -> None:
        """Add section 6.2 learning moment evaluation.

        Args:
            document: Word document being built.
            moment_entries: SEA moment rows.
        """

        document.add_heading("6.2 INFORME DE EVALUACIÓN DE MOMENTOS DE APRENDIZAJE", level=2)
        rows = [
            [
                _moment_label(row.get("moment_type")),
                row.get("indicator_formula") or "No registrada",
                row.get("baseline") or "No registrada",
                row.get("insights") or "No registrado",
                row.get("pedagogical_decision")
                or row.get("curricular_adjustment")
                or row.get("improvement_strategy")
                or "No registrada",
                row.get("evidence_link") or "No registrada",
            ]
            for row in moment_entries
        ]
        add_institutional_table(
            document,
            headers=["Momento", "Fórmula", "Línea base", "Análisis", "Decisión o estrategia", "Evidencia"],
            rows=rows,
            empty_message="No se registró evaluación de momentos de aprendizaje.",
        )

    def _add_improvement_plan(self, document: Document, improvement_actions: list[dict[str, Any]]) -> None:
        """Add section 6.3 continuous improvement plan.

        Args:
            document: Word document being built.
            improvement_actions: SEA improvement rows.
        """

        document.add_heading("6.3 PLAN DE MEJORAMIENTO CONTINUO", level=2)
        rows = [
            [
                _moment_label(row.get("moment_type")),
                row.get("impacted_competence") or "No especificada",
                row.get("key_finding") or "No registrado",
                row.get("improvement_action") or "No registrada",
                row.get("responsible") or "No especificado",
                row.get("target") or "No registrada",
                row.get("tracking_indicator") or "No registrado",
                _status_label(row.get("status")),
            ]
            for row in improvement_actions
        ]
        add_institutional_table(
            document,
            headers=["Momento", "Competencia", "Hallazgo", "Acción", "Responsable", "Meta", "Indicador", "Estado"],
            rows=rows,
            empty_message="No se registraron acciones de mejoramiento continuo.",
        )

    def _add_metaevaluation_follow_up(
        self,
        document: Document,
        report: dict[str, Any],
        improvement_actions: list[dict[str, Any]],
        evidence_files: list[dict[str, Any]],
    ) -> None:
        """Add section 6.4 SEA evaluation follow-up.

        Args:
            document: Word document being built.
            report: SEA report header row.
            improvement_actions: SEA improvement rows.
            evidence_files: Evidence metadata rows.
        """

        document.add_heading("6.4 SEGUIMIENTO A LA EVALUACIÓN DEL SEA", level=2)
        add_institutional_table(
            document,
            headers=["Campo", "Información"],
            rows=[
                ["Observaciones sobre evaluación", report.get("evaluation_observations") or "No registradas"],
                ["Conclusiones de metaevaluación", report.get("meta_conclusions") or "No registradas"],
                ["Observaciones de metaevaluación", report.get("meta_observations") or "No registradas"],
                ["Acciones sobre rúbricas, pruebas o resultados", len(improvement_actions)],
                ["Evidencias físicas cargadas", _evidence_files_text(evidence_files)],
            ],
            empty_message="No hay información de seguimiento a la evaluación SEA.",
        )

    def _build_moment_chart(self, moment_entries: list[dict[str, Any]]) -> BytesIO | None:
        """Build a chart with moment entry counts.

        Args:
            moment_entries: SEA moment rows.

        Returns:
            BytesIO | None: PNG stream or None when no data exists.
        """

        counts = _count_by(moment_entries, "moment_type")
        if not counts:
            return None
        labels = [_moment_label(key) for key in counts.keys()]
        values = list(counts.values())

        fig, axis = plt.subplots(figsize=(7, 3.5))
        bars = axis.bar(labels, values, color=CHART_COLORS[: len(values)])
        axis.set_ylabel("Registros")
        axis.set_title("Registros por momento SEA")
        axis.spines["top"].set_visible(False)
        axis.spines["right"].set_visible(False)
        for bar, value in zip(bars, values, strict=True):
            axis.text(bar.get_x() + bar.get_width() / 2, value + 0.05, str(value), ha="center", va="bottom", fontsize=9)
        fig.tight_layout()

        image = BytesIO()
        fig.savefig(image, format="png", dpi=160)
        plt.close(fig)
        image.seek(0)
        return image

    def _build_status_chart(self, improvement_actions: list[dict[str, Any]]) -> BytesIO | None:
        """Build a chart with improvement action statuses.

        Args:
            improvement_actions: SEA improvement rows.

        Returns:
            BytesIO | None: PNG stream or None when no data exists.
        """

        counts = _count_by(improvement_actions, "status")
        if not counts:
            return None
        labels = [_status_label(key) for key in counts.keys()]
        values = list(counts.values())

        fig, axis = plt.subplots(figsize=(7, 3.5))
        bars = axis.bar(labels, values, color=CHART_COLORS[: len(values)])
        axis.set_ylabel("Acciones")
        axis.set_title("Estado de acciones de mejoramiento")
        axis.spines["top"].set_visible(False)
        axis.spines["right"].set_visible(False)
        for bar, value in zip(bars, values, strict=True):
            axis.text(bar.get_x() + bar.get_width() / 2, value + 0.05, str(value), ha="center", va="bottom", fontsize=9)
        fig.tight_layout()

        image = BytesIO()
        fig.savefig(image, format="png", dpi=160)
        plt.close(fig)
        image.seek(0)
        return image


def _build_cover_subtitle(report: dict[str, Any]) -> str:
    """Build the report cover subtitle from report metadata.

    Args:
        report: SEA report header row.

    Returns:
        str: Cover subtitle.
    """

    parts = [
        report.get("program_name") or "Programa académico",
        report.get("academic_period") or _format_period(report.get("year"), report.get("period")),
    ]
    return " | ".join(str(part) for part in parts if part)


def _format_period(year: Any, period: Any) -> str:
    """Format an academic period value for display."""

    if year and period:
        return f"{year}-{period}"
    if year:
        return str(year)
    if period:
        return f"Periodo {period}"
    return "No especificado"


def _moment_label(moment_type: Any) -> str:
    """Return a human-readable SEA moment label."""

    return MOMENT_LABELS.get(str(moment_type or ""), str(moment_type or "No especificado"))


def _status_label(status: Any) -> str:
    """Return a human-readable improvement action status."""

    return STATUS_LABELS.get(str(status or ""), str(status or "No especificado"))


def _format_indicator_value(row: dict[str, Any]) -> str:
    """Format one indicator value from a SEA moment row."""

    if row.get("indicator_value") is not None:
        return _format_number(row["indicator_value"])
    if row.get("achievement_percentage") is not None:
        return f"{_format_number(row['achievement_percentage'])}%"
    expected = row.get("expected_students")
    evaluated = row.get("evaluated_students")
    if expected is not None and evaluated:
        return f"{expected}/{evaluated}"
    return "No registrado"


def _format_number(value: Any) -> str:
    """Format a numeric value for reports."""

    number = float(value or 0)
    if number.is_integer():
        return str(int(number))
    return f"{number:.2f}"


def _count_status(rows: list[dict[str, Any]], status: str) -> int:
    """Count improvement actions by status."""

    return sum(1 for row in rows if row.get("status") == status)


def _count_by(rows: list[dict[str, Any]], key: str) -> dict[str, int]:
    """Count dictionaries by a key."""

    counts: dict[str, int] = {}
    for row in rows:
        value = str(row.get(key) or "none")
        counts[value] = counts.get(value, 0) + 1
    return counts


def _evidence_files_text(evidence_files: Any) -> str:
    """Return evidence filenames for a report row."""

    files = _normalize_evidence_files(evidence_files)
    if files:
        return "; ".join(str(file.get("original_filename") or "Evidencia sin nombre") for file in files)
    return "No se registraron evidencias adjuntas."


def _normalize_evidence_files(raw_value: Any) -> list[dict[str, Any]]:
    """Normalize JSON evidence aggregates returned by PostgreSQL."""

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
