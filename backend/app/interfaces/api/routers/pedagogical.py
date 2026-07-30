"""HTTP routes for pedagogical and didactic strategy follow-up."""

from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import Response

from app.application.use_cases.pedagogical import PedagogicalUseCases
from app.domain.auth.entities import AuthUser
from app.interfaces.api.dependencies import (
    ACADEMIC_CONSULT_ROLES,
    TEACHER_ENTRY_ROLES,
    apply_academic_scope,
    get_pedagogical_use_cases,
    require_roles,
    user_has_any_role,
)
from app.interfaces.api.schemas import (
    ClassroomProjectCreateIn,
    CreatedResourceOut,
    PedagogicalDashboardFilters,
    PedagogicalRecordCreateIn,
)


router = APIRouter(prefix="/pedagogical", tags=["Pedagogical Strategies"])


@router.get("/strategies")
def list_pedagogical_strategies(
    use_cases: Annotated[PedagogicalUseCases, Depends(get_pedagogical_use_cases)],
    _current_user: Annotated[AuthUser, Depends(require_roles(*ACADEMIC_CONSULT_ROLES))],
) -> list[dict]:
    """Return the active strategy catalog for teacher selection."""

    return [strategy.__dict__ for strategy in use_cases.list_strategies()]


@router.get("/strategies/{strategy_id}")
def get_pedagogical_strategy(
    strategy_id: int,
    use_cases: Annotated[PedagogicalUseCases, Depends(get_pedagogical_use_cases)],
    _current_user: Annotated[AuthUser, Depends(require_roles(*ACADEMIC_CONSULT_ROLES))],
) -> dict:
    """Return detailed strategy information before teacher selection."""

    try:
        return use_cases.get_strategy(strategy_id).__dict__
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/records", response_model=CreatedResourceOut, status_code=201)
def create_pedagogical_record(
    payload: PedagogicalRecordCreateIn,
    use_cases: Annotated[PedagogicalUseCases, Depends(get_pedagogical_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*TEACHER_ENTRY_ROLES))],
) -> CreatedResourceOut:
    """Create a pedagogical strategy record for a group."""

    try:
        data = payload.model_dump()
        if user_has_any_role(current_user, {"Docente"}) and not user_has_any_role(
            current_user,
            {"Admin", "Docente Currículo"},
        ):
            data["teacher_id"] = current_user.id
        else:
            scoped_filters = apply_academic_scope(current_user, {"group_id": payload.group_id})
            data["teacher_id"] = use_cases.get_group_teacher_id_for_scope(payload.group_id, scoped_filters)
        record_id = use_cases.create_record(data)
        return CreatedResourceOut(id=record_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/classroom-projects", response_model=CreatedResourceOut, status_code=201)
def create_classroom_project(
    payload: ClassroomProjectCreateIn,
    use_cases: Annotated[PedagogicalUseCases, Depends(get_pedagogical_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*TEACHER_ENTRY_ROLES))],
) -> CreatedResourceOut:
    """Create a classroom project for a teacher's assigned group."""

    try:
        data = payload.model_dump()
        if user_has_any_role(current_user, {"Docente"}) and not user_has_any_role(
            current_user,
            {"Admin", "Docente Currículo"},
        ):
            data["teacher_id"] = current_user.id
        else:
            scoped_filters = apply_academic_scope(current_user, {"group_id": payload.group_id})
            data["teacher_id"] = use_cases.get_group_teacher_id_for_scope(payload.group_id, scoped_filters)
        project_id = use_cases.create_classroom_project(data)
        return CreatedResourceOut(id=project_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/records/{record_id}/evidence", response_model=CreatedResourceOut)
def upload_pedagogical_evidence(
    record_id: int,
    use_cases: Annotated[PedagogicalUseCases, Depends(get_pedagogical_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*TEACHER_ENTRY_ROLES))],
    file: UploadFile = File(...),
) -> CreatedResourceOut:
    """Upload an evidence file for a pedagogical record."""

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


@router.post("/classroom-projects/{project_id}/evidence", response_model=CreatedResourceOut)
def upload_classroom_project_evidence(
    project_id: int,
    use_cases: Annotated[PedagogicalUseCases, Depends(get_pedagogical_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*TEACHER_ENTRY_ROLES))],
    file: UploadFile = File(...),
) -> CreatedResourceOut:
    """Upload an evidence file for a classroom project."""

    try:
        evidence_id = use_cases.attach_classroom_project_evidence(
            project_id=project_id,
            uploaded_by_user_id=current_user.id,
            filename=file.filename or "classroom-project-evidence.bin",
            content_type=file.content_type,
            stream=file.file,
        )
        return CreatedResourceOut(id=evidence_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/dashboard")
def get_pedagogical_dashboard(
    use_cases: Annotated[PedagogicalUseCases, Depends(get_pedagogical_use_cases)],
    filters: Annotated[PedagogicalDashboardFilters, Query()],
    current_user: Annotated[AuthUser, Depends(require_roles(*ACADEMIC_CONSULT_ROLES))],
) -> dict:
    """Return KPI and aggregate data for pedagogical dashboards."""

    scoped_filters = apply_academic_scope(current_user, filters.model_dump(exclude_none=True))
    if not user_has_any_role(current_user, {"Docente"}):
        scoped_filters["_approved_evidence_only"] = True
    return use_cases.get_dashboard(scoped_filters)


@router.get("/filters")
def get_pedagogical_filter_options(
    use_cases: Annotated[PedagogicalUseCases, Depends(get_pedagogical_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*ACADEMIC_CONSULT_ROLES))],
) -> dict:
    """Return selectable filter values for pedagogical dashboards and reports."""

    scoped_filters = apply_academic_scope(current_user, {})
    return use_cases.get_filter_options(scoped_filters)


@router.get("/reports/word")
def download_pedagogical_word_report(
    use_cases: Annotated[PedagogicalUseCases, Depends(get_pedagogical_use_cases)],
    filters: Annotated[PedagogicalDashboardFilters, Depends()],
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
