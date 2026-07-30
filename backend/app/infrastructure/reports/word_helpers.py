"""Shared helpers for DOCX institutional report generators."""

from copy import deepcopy
from io import BytesIO
from pathlib import Path
from typing import Any

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.shared import Pt, RGBColor


BRAND_BLUE = "003B73"


def default_template_path() -> Path:
    """Return the default institutional DOCX template path.

    Returns:
        Path: Absolute path to the bundled institutional Word template.
    """

    return Path(__file__).resolve().parents[3] / "templates" / "Informes-Santoto-30.docx"


def add_page_break(document: Document) -> None:
    """Append a page break paragraph to a Word document.

    Args:
        document: Word document being built.
    """

    document.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def document_to_bytes(document: Document) -> bytes:
    """Serialize a Word document to bytes.

    Args:
        document: Word document to serialize.

    Returns:
        bytes: DOCX binary content.
    """

    output = BytesIO()
    document.save(output)
    return output.getvalue()


def apply_institutional_report_format(document: Document) -> None:
    """Apply readable typography to a generated institutional report body.

    Args:
        document: Word document whose paragraphs and tables should be formatted.
    """

    for paragraph in document.paragraphs:
        _style_report_paragraph(paragraph, inside_table=False)
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    _style_report_paragraph(paragraph, inside_table=True)


def merge_content_into_template(
    content: Document,
    template_path: Path,
    cover_title: str | None = None,
    cover_subtitle: str | None = None,
) -> Document:
    """Insert report content between the opening and closing template pages.

    The institutional template has a mandatory opening cover and a mandatory
    closing cover. The helper uses rendered page-break markers from Word to
    replace the sample middle content while preserving both covers.

    Args:
        content: Report body document.
        template_path: Institutional Word template path.
        cover_title: Optional text used to replace the opening cover title.
        cover_subtitle: Optional text used to replace the opening cover subtitle.

    Returns:
        Document: Template document with report content inserted.
    """

    template = Document(template_path)
    _replace_cover_placeholders(template, cover_title, cover_subtitle)
    rendered_break_indexes = [
        index
        for index, paragraph in enumerate(template.paragraphs)
        if "lastRenderedPageBreak" in paragraph._p.xml
    ]
    if len(rendered_break_indexes) < 2:
        return content

    content_start = rendered_break_indexes[0]
    closing_start = rendered_break_indexes[-1]
    closing_element = template.paragraphs[closing_start]._element
    for paragraph in template.paragraphs[content_start:closing_start]:
        paragraph._element.getparent().remove(paragraph._element)
    for element in list(content.element.body):
        if element.tag.endswith("}sectPr"):
            continue
        copied_element = deepcopy(element)
        _copy_element_relationships(copied_element, content, template)
        closing_element.addprevious(copied_element)
    return template


def apply_template_or_use_content(
    content: Document,
    template_path: Path,
    cover_title: str | None = None,
    cover_subtitle: str | None = None,
) -> Document:
    """Apply the institutional template when it is available.

    Args:
        content: Report body document.
        template_path: Institutional Word template path.
        cover_title: Optional text used to replace the opening cover title.
        cover_subtitle: Optional text used to replace the opening cover subtitle.

    Returns:
        Document: Templated document or plain content document.
    """

    if template_path.exists():
        return merge_content_into_template(content, template_path, cover_title, cover_subtitle)
    return content


def add_kpi_table(
    document: Document,
    title: str,
    kpis: dict[str, Any],
    labels: dict[str, str],
    metric_header: str = "Metric",
    value_header: str = "Value",
) -> None:
    """Add a reusable two-column KPI table.

    Args:
        document: Word document being built.
        title: Heading shown before the KPI table.
        kpis: Dashboard KPI values keyed by technical name.
        labels: Mapping of KPI keys to human-readable labels.
        metric_header: Header for the metric column.
        value_header: Header for the value column.
    """

    document.add_heading(title, level=2)
    table = document.add_table(rows=1, cols=2)
    table.style = "Table Grid"
    table.rows[0].cells[0].text = metric_header
    table.rows[0].cells[1].text = value_header
    _style_header_row(table.rows[0].cells)
    for key, label in labels.items():
        row = table.add_row().cells
        row[0].text = label
        row[1].text = str(kpis.get(key, 0))


def add_institutional_table(
    document: Document,
    headers: list[str],
    rows: list[list[Any]],
    empty_message: str,
) -> None:
    """Add a table with the standard institutional grid style.

    Args:
        document: Word document being built.
        headers: Header labels in display order.
        rows: Row values already transformed for display.
        empty_message: Text shown when there are no rows.
    """

    if not rows:
        document.add_paragraph(empty_message)
        return

    table = document.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    for index, header in enumerate(headers):
        table.rows[0].cells[index].text = header
    _style_header_row(table.rows[0].cells)
    for values in rows:
        row = table.add_row().cells
        for index, value in enumerate(values):
            row[index].text = str(value or "")


def _style_header_row(cells: Any) -> None:
    """Apply a clean institutional style to a table header row.

    Args:
        cells: Header row cells to style.
    """

    for cell in cells:
        _set_cell_shading(cell, BRAND_BLUE)
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.bold = True
                run.font.color.rgb = RGBColor(255, 255, 255)


def _set_cell_shading(cell: Any, fill: str) -> None:
    """Set a table cell background color.

    Args:
        cell: Word table cell.
        fill: Hex color without `#`.
    """

    properties = cell._tc.get_or_add_tcPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), fill)
    properties.append(shading)


def _style_report_paragraph(paragraph: Any, inside_table: bool) -> None:
    """Apply spacing, alignment, and heading styling to one paragraph.

    Args:
        paragraph: Paragraph to format.
        inside_table: Whether the paragraph belongs to a table cell.
    """

    text = paragraph.text.strip()
    if not text:
        return

    style_name = paragraph.style.name if paragraph.style is not None else ""
    heading_level = _heading_level(style_name)
    paragraph_format = paragraph.paragraph_format
    paragraph_format.line_spacing = 1.08 if inside_table else 1.18
    paragraph_format.space_after = Pt(3 if inside_table else 7)
    paragraph_format.space_before = Pt(0)

    if heading_level is not None:
        paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
        paragraph_format.keep_with_next = True
        paragraph_format.space_before = Pt({1: 10, 2: 14, 3: 10, 4: 8}.get(heading_level, 8))
        paragraph_format.space_after = Pt({1: 12, 2: 8, 3: 6, 4: 5}.get(heading_level, 5))
        _style_heading_runs(paragraph, heading_level)
        return

    if text.startswith("Gráfico"):
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph_format.space_before = Pt(7)
        paragraph_format.space_after = Pt(5)
        for run in paragraph.runs:
            run.bold = True
            run.font.color.rgb = RGBColor(0, 59, 115)
            run.font.size = Pt(9.5)
        return

    paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT if inside_table else WD_ALIGN_PARAGRAPH.JUSTIFY
    for run in paragraph.runs:
        if run.text:
            run.font.size = Pt(9 if inside_table else 10.5)


def _heading_level(style_name: str) -> int | None:
    """Return the numeric level for a Word heading style.

    Args:
        style_name: Paragraph style name.

    Returns:
        int | None: Heading level when the style is a heading.
    """

    if not style_name.lower().startswith("heading "):
        return None
    try:
        return int(style_name.split()[-1])
    except ValueError:
        return None


def _style_heading_runs(paragraph: Any, heading_level: int) -> None:
    """Apply direct visual styling to heading text runs.

    Args:
        paragraph: Heading paragraph.
        heading_level: Numeric heading level.
    """

    sizes = {1: 16, 2: 13, 3: 11.5, 4: 10.5}
    for run in paragraph.runs:
        run.bold = True
        run.font.color.rgb = RGBColor(0, 59, 115)
        run.font.size = Pt(sizes.get(heading_level, 10.5))


def _replace_cover_placeholders(
    document: Document,
    cover_title: str | None,
    cover_subtitle: str | None,
) -> None:
    """Replace title placeholders in the opening cover text boxes.

    Args:
        document: Template document being prepared.
        cover_title: Replacement for `TÍTULO` placeholders.
        cover_subtitle: Replacement for `SUBTÍTULO` placeholders.
    """

    replacements = {
        "TÍTULO": cover_title,
        "SUBTÍTULO": cover_subtitle,
    }
    for text_element in document.element.iter(qn("w:t")):
        replacement = replacements.get(text_element.text or "")
        if replacement:
            text_element.text = replacement


def _copy_element_relationships(element: Any, source: Document, target: Document) -> None:
    """Copy relationships referenced by a moved XML element.

    Images in DOCX content are stored as relationships, not only as XML. When
    report body XML is copied into the institutional template, the referenced
    image relationship IDs must be recreated in the target document and the XML
    references must be updated.

    Args:
        element: Copied XML element that will be inserted into the template.
        source: Source document that owns the original relationships.
        target: Target template document that needs equivalent relationships.
    """

    relationship_attributes = {qn("r:embed"), qn("r:link"), qn("r:id")}
    for child in element.iter():
        for attribute_name, relationship_id in list(child.attrib.items()):
            if attribute_name not in relationship_attributes:
                continue
            if relationship_id not in source.part.rels:
                continue
            relationship = source.part.rels[relationship_id]
            if relationship.reltype == RT.IMAGE and not relationship.is_external:
                new_relationship_id, _image = target.part.get_or_add_image(BytesIO(relationship.target_part.blob))
                child.set(attribute_name, new_relationship_id)
