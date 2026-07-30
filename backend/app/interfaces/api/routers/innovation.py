"""HTTP routes for entrepreneurship and innovation follow-up."""

from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import Response

from app.application.use_cases.innovation import InnovationUseCases
from app.domain.auth.entities import AuthUser
from app.interfaces.api.dependencies import (
    ACADEMIC_CONSULT_ROLES,
    INNOVATION_ENTRY_ROLES,
    apply_academic_scope,
    get_innovation_use_cases,
    require_roles,
    user_has_any_role,
)
from app.interfaces.api.schemas import (
    CreatedResourceOut,
    InnovationDashboardFilters,
    InnovationRecordCreateIn,
)


router = APIRouter(prefix="/innovation", tags=["Entrepreneurship and Innovation"])


@router.post("/records", response_model=CreatedResourceOut, status_code=201)
def create_innovation_record(
    payload: InnovationRecordCreateIn,
    use_cases: Annotated[InnovationUseCases, Depends(get_innovation_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*INNOVATION_ENTRY_ROLES))],
) -> CreatedResourceOut:
    """Create an entrepreneurship or innovation record for one teacher group."""

    try:
        data = payload.model_dump()
        data["program_id"] = None
        data["leader_id"] = current_user.id
        record_id = use_cases.create_record(data)
        return CreatedResourceOut(id=record_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/records/{record_id}/evidence", response_model=CreatedResourceOut)
def upload_innovation_evidence(
    record_id: int,
    use_cases: Annotated[InnovationUseCases, Depends(get_innovation_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*INNOVATION_ENTRY_ROLES))],
    file: UploadFile = File(...),
) -> CreatedResourceOut:
    """Upload an evidence file for an innovation record."""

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
def get_innovation_dashboard(
    use_cases: Annotated[InnovationUseCases, Depends(get_innovation_use_cases)],
    filters: Annotated[InnovationDashboardFilters, Query()],
    current_user: Annotated[AuthUser, Depends(require_roles(*ACADEMIC_CONSULT_ROLES))],
) -> dict:
    """Return KPI and aggregate data for innovation dashboards."""

    scoped_filters = apply_academic_scope(current_user, filters.model_dump(exclude_none=True))
    if not user_has_any_role(current_user, {"Docente"}):
        scoped_filters["_approved_evidence_only"] = True
    return use_cases.get_dashboard(scoped_filters)


@router.get("/filters")
def get_innovation_filter_options(
    use_cases: Annotated[InnovationUseCases, Depends(get_innovation_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*ACADEMIC_CONSULT_ROLES))],
) -> dict:
    """Return selectable filter values for innovation dashboards and reports."""

    scoped_filters = apply_academic_scope(current_user, {})
    return use_cases.get_filter_options(scoped_filters)


@router.get("/reports/word")
def download_innovation_word_report(
    use_cases: Annotated[InnovationUseCases, Depends(get_innovation_use_cases)],
    filters: Annotated[InnovationDashboardFilters, Depends()],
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
