"""Public MVP report endpoints."""

from datetime import date

from fastapi import APIRouter, Depends
from fastapi.responses import Response

from app.domain.auth.entities import AuthUser
from app.interfaces.api.dependencies import get_current_ready_user


router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/demo-pdf")
def download_demo_pdf(current_user: AuthUser = Depends(get_current_ready_user)) -> Response:
    """Return a compact PDF report for the public MVP demo."""

    pdf_content = _build_demo_pdf(current_user)
    return Response(
        content=pdf_content,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="gcsantoto-avance-mvp.pdf"'},
    )


def _build_demo_pdf(current_user: AuthUser) -> bytes:
    role_name = current_user.roles[0].name if current_user.roles else "Sin rol"
    lines = [
        "gcSantoto - Avance MVP publico",
        f"Fecha: {date.today().isoformat()}",
        f"Usuario demo: {current_user.name}",
        f"Rol activo: {role_name}",
        "",
        "Alcance funcional incluido:",
        "- Autenticacion local con roles academicos.",
        "- Modulos curriculares con datos ficticios.",
        "- Consulta de evidencias y reportes por modulo.",
        "- Generacion de PDF desde el backend.",
        "",
        "Alcance deshabilitado en esta version:",
        "- Notificaciones institucionales.",
        "- Operacion completa de Ruta SEA.",
        "- Datos reales, credenciales o integraciones privadas.",
    ]
    return _render_text_pdf(lines)


def _render_text_pdf(lines: list[str]) -> bytes:
    escaped_lines = [_escape_pdf_text(line) for line in lines]
    text_commands = ["BT", "/F1 12 Tf", "72 760 Td", "16 TL"]
    for index, line in enumerate(escaped_lines):
        if index == 0:
            text_commands.append(f"({line}) Tj")
        else:
            text_commands.append(f"T* ({line}) Tj")
    text_commands.append("ET")
    stream = "\n".join(text_commands).encode("latin-1", errors="replace")

    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(stream)).encode("ascii") + b" >>\nstream\n" + stream + b"\nendstream",
    ]

    output = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for object_number, body in enumerate(objects, start=1):
        offsets.append(len(output))
        output.extend(f"{object_number} 0 obj\n".encode("ascii"))
        output.extend(body)
        output.extend(b"\nendobj\n")

    xref_offset = len(output)
    output.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    output.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        output.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    output.extend(
        (
            "trailer\n"
            f"<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            "startxref\n"
            f"{xref_offset}\n"
            "%%EOF\n"
        ).encode("ascii")
    )
    return bytes(output)


def _escape_pdf_text(value: str) -> str:
    normalized = value.encode("latin-1", errors="replace").decode("latin-1")
    return normalized.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
