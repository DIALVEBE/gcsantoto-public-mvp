"""HTTP routes for Saber Pro follow-up."""

from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import Response

from app.application.use_cases.saber_pro import SaberProUseCases
from app.domain.auth.entities import AuthUser
from app.interfaces.api.dependencies import (
    ACADEMIC_CONSULT_ROLES,
    TEACHER_ENTRY_ROLES,
    apply_academic_scope,
    get_saber_pro_use_cases,
    require_roles,
    user_has_any_role,
)
from app.interfaces.api.schemas import (
    CreatedResourceOut,
    SaberProDashboardFilters,
    SaberProRecordCreateIn,
)


router = APIRouter(prefix="/saber-pro", tags=["Saber Pro Follow-up"])


@router.get("/skills")
def list_saber_pro_skills(
    use_cases: Annotated[SaberProUseCases, Depends(get_saber_pro_use_cases)],
    _current_user: Annotated[AuthUser, Depends(require_roles(*ACADEMIC_CONSULT_ROLES))],
) -> list[dict]:
    """Return the active Saber Pro skill catalog."""

    return [skill.__dict__ for skill in use_cases.list_skills()]


@router.get("/skills/{skill_id}")
def get_saber_pro_skill(
    skill_id: int,
    use_cases: Annotated[SaberProUseCases, Depends(get_saber_pro_use_cases)],
    _current_user: Annotated[AuthUser, Depends(require_roles(*ACADEMIC_CONSULT_ROLES))],
) -> dict:
    """Return detailed skill information before optional selection."""

    try:
        return use_cases.get_skill(skill_id).__dict__
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/records", response_model=CreatedResourceOut, status_code=201)
def create_saber_pro_record(
    payload: SaberProRecordCreateIn,
    use_cases: Annotated[SaberProUseCases, Depends(get_saber_pro_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*TEACHER_ENTRY_ROLES))],
) -> CreatedResourceOut:
    """Create a Saber Pro strategy record for one teacher group."""

    try:
        data = payload.model_dump()
        data["program_id"] = None
        data["teacher_id"] = current_user.id
        record_id = use_cases.create_record(data)
        return CreatedResourceOut(id=record_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/records/{record_id}/evidence", response_model=CreatedResourceOut)
def upload_saber_pro_evidence(
    record_id: int,
    use_cases: Annotated[SaberProUseCases, Depends(get_saber_pro_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*TEACHER_ENTRY_ROLES))],
    file: UploadFile = File(...),
) -> CreatedResourceOut:
    """Upload an evidence file for a Saber Pro record."""

    try:
        evidence_id = use_cases.attach_evidence(
            record_id=record_id,
            uploaded_by_user_id=current_user.id,
            filename=file.filename or "evidence.bin",
            content_type=file.content_type,
            stream=file.file,
        )
        return CreatedResourceOut(id=evidence_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/dashboard")
def get_saber_pro_dashboard(
    use_cases: Annotated[SaberProUseCases, Depends(get_saber_pro_use_cases)],
    filters: Annotated[SaberProDashboardFilters, Query()],
    current_user: Annotated[AuthUser, Depends(require_roles(*ACADEMIC_CONSULT_ROLES))],
) -> dict:
    """Return KPI and aggregate data for Saber Pro dashboards."""

    scoped_filters = apply_academic_scope(current_user, filters.model_dump(exclude_none=True))
    if not user_has_any_role(current_user, {"Docente"}):
        scoped_filters["_approved_evidence_only"] = True
    return use_cases.get_dashboard(scoped_filters)


@router.get("/filters")
def get_saber_pro_filter_options(
    use_cases: Annotated[SaberProUseCases, Depends(get_saber_pro_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*ACADEMIC_CONSULT_ROLES))],
) -> dict:
    """Return selectable filter values for Saber Pro dashboards and reports."""

    scoped_filters = apply_academic_scope(current_user, {})
    return use_cases.get_filter_options(scoped_filters)


@router.get("/reports/word")
def download_saber_pro_word_report(
    use_cases: Annotated[SaberProUseCases, Depends(get_saber_pro_use_cases)],
    filters: Annotated[SaberProDashboardFilters, Depends()],
    current_user: Annotated[AuthUser, Depends(require_roles(*ACADEMIC_CONSULT_ROLES))],
    include_attachments: bool = Query(False, description="Download a ZIP with the Word report and scoped evidence files."),
) -> Response:
    """Generate a Word report or a ZIP package with evidence attachments."""

    scoped_filters = apply_academic_scope(current_user, filters.model_dump(exclude_none=True))
    if not user_has_any_role(current_user, {"Docente"}):
        scoped_filters["_approved_evidence_only"] = True
    download = use_cases.build_report_download(scoped_filters, include_attachments)
    return Response(
        content=download.content,
        media_type=download.media_type,
        headers={"Content-Disposition": f'attachment; filename="{download.filename}"'},
    )
