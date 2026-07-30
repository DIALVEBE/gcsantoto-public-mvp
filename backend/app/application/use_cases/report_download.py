"""Helpers for building report downloads with optional evidence attachments."""

from __future__ import annotations

import json
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from re import sub
from typing import Any, Iterable
from zipfile import ZIP_DEFLATED, ZipFile


DOCX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
ZIP_MEDIA_TYPE = "application/zip"
MAX_ATTACHMENT_COUNT = 100
MAX_SINGLE_ATTACHMENT_BYTES = 25 * 1024 * 1024
MAX_TOTAL_ATTACHMENT_BYTES = 100 * 1024 * 1024


@dataclass(frozen=True)
class ReportDownload:
    """Binary report response prepared for an HTTP download.

    Attributes:
        content: File bytes returned by the API.
        filename: Suggested download filename.
        media_type: HTTP media type for the content.
    """

    content: bytes
    filename: str
    media_type: str


@dataclass(frozen=True)
class EvidenceAttachment:
    """Evidence file metadata selected for a report package.

    Attributes:
        section: Human-readable section name.
        record_label: Human-readable record label.
        original_filename: Filename shown to users.
        storage_path: Local file path where the evidence is stored.
        file_size: Size stored in database, when available.
    """

    section: str
    record_label: str
    original_filename: str
    storage_path: str
    file_size: int | None


def build_report_download(
    report_content: bytes,
    report_filename: str,
    dashboard: dict[str, Any],
    include_attachments: bool,
) -> ReportDownload:
    """Build a Word-only or ZIP-with-evidence report download.

    Args:
        report_content: Generated DOCX bytes.
        report_filename: Suggested DOCX filename.
        dashboard: Dashboard data used to discover scoped evidence files.
        include_attachments: Whether to package evidence files in a ZIP.

    Returns:
        ReportDownload: Download content, filename, and media type.
    """

    if not include_attachments:
        return ReportDownload(report_content, report_filename, DOCX_MEDIA_TYPE)

    zip_content = _build_zip_package(report_content, report_filename, _iter_dashboard_evidence(dashboard))
    return ReportDownload(zip_content, _zip_filename(report_filename), ZIP_MEDIA_TYPE)


def _build_zip_package(
    report_content: bytes,
    report_filename: str,
    attachments: Iterable[EvidenceAttachment],
) -> bytes:
    """Build a ZIP package with the report, evidence files, and a manifest.

    Args:
        report_content: Generated DOCX bytes.
        report_filename: Suggested DOCX filename.
        attachments: Evidence files selected from scoped dashboard data.

    Returns:
        bytes: ZIP package bytes.
    """

    output = BytesIO()
    manifest_lines = [
        "Manifiesto de evidencias",
        "========================",
        "",
        "El archivo Word siempre resume las evidencias reportadas.",
        "Este paquete incluye los archivos físicos disponibles dentro de los límites de seguridad configurados.",
        "",
    ]
    added_count = 0
    skipped_count = 0
    total_bytes = 0

    with ZipFile(output, "w", compression=ZIP_DEFLATED) as package:
        package.writestr(f"reporte/{_safe_filename(report_filename)}", report_content)

        for attachment in attachments:
            if added_count >= MAX_ATTACHMENT_COUNT:
                skipped_count += 1
                manifest_lines.append(
                    f"OMITIDA | {attachment.section} | {attachment.record_label} | "
                    f"{attachment.original_filename} | límite de {MAX_ATTACHMENT_COUNT} adjuntos alcanzado"
                )
                continue

            path = Path(attachment.storage_path)
            if not path.is_file():
                skipped_count += 1
                manifest_lines.append(
                    f"NO DISPONIBLE | {attachment.section} | {attachment.record_label} | "
                    f"{attachment.original_filename} | archivo no encontrado en almacenamiento"
                )
                continue

            actual_size = path.stat().st_size
            if actual_size > MAX_SINGLE_ATTACHMENT_BYTES:
                skipped_count += 1
                manifest_lines.append(
                    f"OMITIDA | {attachment.section} | {attachment.record_label} | "
                    f"{attachment.original_filename} | supera el límite por archivo de {_format_bytes(MAX_SINGLE_ATTACHMENT_BYTES)}"
                )
                continue

            if total_bytes + actual_size > MAX_TOTAL_ATTACHMENT_BYTES:
                skipped_count += 1
                manifest_lines.append(
                    f"OMITIDA | {attachment.section} | {attachment.record_label} | "
                    f"{attachment.original_filename} | supera el límite total de {_format_bytes(MAX_TOTAL_ATTACHMENT_BYTES)}"
                )
                continue

            added_count += 1
            total_bytes += actual_size
            archive_path = (
                f"evidencias/{_safe_filename(attachment.section)}/"
                f"{_safe_filename(attachment.record_label)}/"
                f"{added_count:03d}-{_safe_filename(attachment.original_filename)}"
            )
            package.write(path, archive_path)
            manifest_lines.append(
                f"INCLUIDA | {attachment.section} | {attachment.record_label} | "
                f"{attachment.original_filename} | {archive_path} | {_format_bytes(actual_size)}"
            )

        if added_count == 0 and skipped_count == 0:
            manifest_lines.append("No se encontraron archivos de evidencia para los filtros seleccionados.")

        manifest_lines.extend(
            [
                "",
                f"Adjuntos incluidos: {added_count}",
                f"Adjuntos omitidos o no disponibles: {skipped_count}",
                f"Tamaño total incluido: {_format_bytes(total_bytes)}",
            ]
        )
        package.writestr("evidencias/manifiesto-evidencias.txt", "\n".join(manifest_lines))

    output.seek(0)
    return output.getvalue()


def _iter_dashboard_evidence(dashboard: dict[str, Any]) -> Iterable[EvidenceAttachment]:
    """Yield evidence files visible in dashboard rows.

    Args:
        dashboard: Dashboard data with optional `evidence_files` lists.

    Yields:
        EvidenceAttachment: Evidence file metadata ready for packaging.
    """

    sections = [
        ("records", "Registros"),
        ("classroom_projects", "Proyectos de aula"),
    ]
    for section_key, section_label in sections:
        for row in dashboard.get(section_key, []) or []:
            record_label = _record_label(row)
            for evidence in _normalize_evidence_files(row.get("evidence_files")):
                filename = str(evidence.get("original_filename") or "evidencia.bin")
                storage_path = str(evidence.get("storage_path") or "")
                if not storage_path:
                    continue
                yield EvidenceAttachment(
                    section=section_label,
                    record_label=record_label,
                    original_filename=filename,
                    storage_path=storage_path,
                    file_size=_optional_int(evidence.get("file_size")),
                )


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


def _record_label(row: dict[str, Any]) -> str:
    """Build a compact label for an evidence owner row.

    Args:
        row: Dashboard row.

    Returns:
        str: Human-readable label used as ZIP folder name.
    """

    parts = [
        row.get("subject_name"),
        f"grupo-{row.get('group_name')}" if row.get("group_name") else None,
        row.get("strategy_name") or row.get("project") or row.get("strategy"),
        f"id-{row.get('id')}" if row.get("id") else None,
    ]
    return " - ".join(str(part) for part in parts if part) or "registro"


def _safe_filename(value: str) -> str:
    """Return a ZIP-safe filename component.

    Args:
        value: Raw filename or folder label.

    Returns:
        str: Sanitized filename.
    """

    name = Path(value).name if "." in value else value
    safe = sub(r"[^A-Za-z0-9._ -]+", "-", name).strip(" .-")
    return safe[:120] or "archivo"


def _zip_filename(report_filename: str) -> str:
    """Convert a report DOCX filename to a ZIP filename.

    Args:
        report_filename: Suggested DOCX filename.

    Returns:
        str: ZIP filename.
    """

    path = Path(report_filename)
    return f"{path.stem or 'reporte'}-con-evidencias.zip"


def _optional_int(value: Any) -> int | None:
    """Convert an optional value to int.

    Args:
        value: Raw value.

    Returns:
        int | None: Parsed integer or None.
    """

    try:
        return int(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _format_bytes(value: int) -> str:
    """Format bytes as a readable size.

    Args:
        value: Byte count.

    Returns:
        str: Human-readable size.
    """

    if value >= 1024 * 1024:
        return f"{value / (1024 * 1024):.1f} MB"
    if value >= 1024:
        return f"{value / 1024:.1f} KB"
    return f"{value} bytes"
