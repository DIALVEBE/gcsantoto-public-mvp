"""HTTP routes for SEA route follow-up."""

from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import Response

from app.application.use_cases.syllabus import SyllabusUseCases
from app.application.use_cases.sea import SeaUseCases
from app.domain.auth.entities import AuthUser
from app.interfaces.api.dependencies import (
    SEA_CONSULT_ROLES,
    SEA_ENTRY_ROLES,
    STUDENT_ROLES,
    apply_academic_scope,
    get_sea_use_cases,
    get_syllabus_use_cases,
    require_roles,
    user_has_any_role,
)
from app.interfaces.api.schemas import (
    CreatedResourceOut,
    QuestionBankCreateIn,
    SeaDashboardFilters,
    SeaReportUpsertIn,
    StudyPlanEntryProfileIn,
    StudentSurveyReopenRequestIn,
    StudentSurveySubmitIn,
    SubmitAnswersOut,
    SurveyReopenDecisionIn,
    ReopenStudentSurveyAttemptOut,
    SurveyPublishIn,
)


router = APIRouter(prefix="/sea", tags=["SEA Route"])
ENTRY_PROFILE_EDIT_ROLES = ("Admin", "Decano División", "Decano Facultad")


@router.post("/reports", response_model=CreatedResourceOut, status_code=201)
def upsert_sea_report(
    payload: SeaReportUpsertIn,
    use_cases: Annotated[SeaUseCases, Depends(get_sea_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*SEA_ENTRY_ROLES))],
) -> CreatedResourceOut:
    """Create or update a SEA report using the official 2026 format."""

    try:
        data = payload.model_dump()
        data["created_by_user_id"] = current_user.id
        if not user_has_any_role(current_user, {"Admin"}):
            scoped_filters = apply_academic_scope(current_user, {"program_id": payload.program_id}, module="sea")
            use_cases.assert_program_in_scope(payload.program_id, scoped_filters)
            data["responsible_user_id"] = current_user.id
        report_id = use_cases.upsert_report(data)
        return CreatedResourceOut(id=report_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/reports/{report_id}")
def get_sea_report(
    report_id: int,
    use_cases: Annotated[SeaUseCases, Depends(get_sea_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*SEA_CONSULT_ROLES))],
) -> dict:
    """Return one SEA report with moments, metaevaluation rows, and evidence."""

    try:
        report = use_cases.get_report(report_id)
        _assert_report_scope(current_user, report["report"])
        return report
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/reports/{report_id}/evidence", response_model=CreatedResourceOut)
def upload_sea_evidence(
    report_id: int,
    use_cases: Annotated[SeaUseCases, Depends(get_sea_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*SEA_ENTRY_ROLES))],
    file: UploadFile = File(...),
) -> CreatedResourceOut:
    """Upload an evidence file for a SEA report."""

    try:
        evidence_id = use_cases.attach_evidence(
            report_id=report_id,
            uploaded_by_user_id=current_user.id,
            filename=file.filename or "evidence.bin",
            content_type=file.content_type,
            stream=file.file,
        )
        return CreatedResourceOut(id=evidence_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/dashboard")
def get_sea_dashboard(
    use_cases: Annotated[SeaUseCases, Depends(get_sea_use_cases)],
    filters: Annotated[SeaDashboardFilters, Query()],
    current_user: Annotated[AuthUser, Depends(require_roles(*SEA_CONSULT_ROLES))],
) -> dict:
    """Return KPI and report data for SEA dashboards."""

    scoped_filters = apply_academic_scope(current_user, filters.model_dump(exclude_none=True), module="sea")
    return use_cases.get_dashboard(scoped_filters)


@router.get("/filters")
def get_sea_filter_options(
    use_cases: Annotated[SeaUseCases, Depends(get_sea_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*SEA_CONSULT_ROLES))],
) -> dict:
    """Return selectable filter values for SEA dashboards and reports."""

    scoped_filters = apply_academic_scope(current_user, {}, module="sea")
    return use_cases.get_filter_options(scoped_filters)


@router.get("/study-plans/{study_plan_id}/entry-profile")
def get_study_plan_entry_profile(
    study_plan_id: int,
    use_cases: Annotated[SeaUseCases, Depends(get_sea_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*SEA_CONSULT_ROLES))],
) -> dict:
    """Return the entry profile for one study plan inside the user's scope."""

    try:
        scoped_filters = apply_academic_scope(current_user, {}, module="sea")
        return use_cases.get_study_plan_entry_profile(study_plan_id, scoped_filters)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.put("/study-plans/{study_plan_id}/entry-profile")
def update_study_plan_entry_profile(
    study_plan_id: int,
    payload: StudyPlanEntryProfileIn,
    use_cases: Annotated[SeaUseCases, Depends(get_sea_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*ENTRY_PROFILE_EDIT_ROLES))],
) -> dict:
    """Update the entry profile for one study plan inside the user's scope."""

    try:
        scoped_filters = apply_academic_scope(current_user, {}, module="sea")
        return use_cases.update_study_plan_entry_profile(
            study_plan_id,
            payload.entry_profile,
            current_user.id,
            scoped_filters,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/question-banks")
def list_sea_question_banks(
    syllabus_use_cases: Annotated[SyllabusUseCases, Depends(get_syllabus_use_cases)],
    sea_use_cases: Annotated[SeaUseCases, Depends(get_sea_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*SEA_CONSULT_ROLES))],
    program_id: int | None = None,
    include_global: bool = True,
) -> list[dict]:
    """List question banks that can be reused for SEA tests."""

    if program_id is not None and not user_has_any_role(current_user, {"Admin"}):
        scoped_filters = apply_academic_scope(current_user, {"program_id": program_id}, module="sea")
        sea_use_cases.assert_program_in_scope(program_id, scoped_filters)
    return syllabus_use_cases.list_question_banks(program_id=program_id, include_global=include_global)


@router.post("/question-banks", response_model=CreatedResourceOut, status_code=201)
def create_sea_question_bank(
    payload: QuestionBankCreateIn,
    syllabus_use_cases: Annotated[SyllabusUseCases, Depends(get_syllabus_use_cases)],
    sea_use_cases: Annotated[SeaUseCases, Depends(get_sea_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*SEA_ENTRY_ROLES))],
) -> CreatedResourceOut:
    """Create a reusable question bank for SEA tests."""

    try:
        if payload.bank_scope == "global" and not user_has_any_role(current_user, {"Admin"}):
            raise HTTPException(status_code=403, detail="Only administrators can create global SEA question banks.")
        if payload.program_id is not None and not user_has_any_role(current_user, {"Admin"}):
            scoped_filters = apply_academic_scope(current_user, {"program_id": payload.program_id}, module="sea")
            sea_use_cases.assert_program_in_scope(payload.program_id, scoped_filters)
        data = payload.model_dump()
        data["creator_id"] = current_user.id
        data["survey_module"] = "sea"
        bank_id = syllabus_use_cases.create_question_bank(data)
        return CreatedResourceOut(id=bank_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/surveys")
def list_sea_surveys(
    syllabus_use_cases: Annotated[SyllabusUseCases, Depends(get_syllabus_use_cases)],
    sea_use_cases: Annotated[SeaUseCases, Depends(get_sea_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*SEA_CONSULT_ROLES))],
    program_id: int | None = None,
) -> list[dict]:
    """List published surveys that can be associated with SEA reports."""

    if program_id is not None and not user_has_any_role(current_user, {"Admin"}):
        scoped_filters = apply_academic_scope(current_user, {"program_id": program_id}, module="sea")
        sea_use_cases.assert_program_in_scope(program_id, scoped_filters)
    return syllabus_use_cases.list_surveys(program_id=program_id, survey_module="sea")


@router.post("/surveys/publish", response_model=CreatedResourceOut, status_code=201)
def publish_sea_survey(
    payload: SurveyPublishIn,
    syllabus_use_cases: Annotated[SyllabusUseCases, Depends(get_syllabus_use_cases)],
    sea_use_cases: Annotated[SeaUseCases, Depends(get_sea_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*SEA_ENTRY_ROLES))],
) -> CreatedResourceOut:
    """Publish a SEA questionnaire from a reusable question bank."""

    try:
        if not user_has_any_role(current_user, {"Admin"}):
            scoped_filters = apply_academic_scope(current_user, {"program_id": payload.program_id}, module="sea")
            sea_use_cases.assert_program_in_scope(payload.program_id, scoped_filters)
        data = payload.model_dump()
        data["creator_id"] = current_user.id
        data["survey_module"] = "sea"
        survey_id = syllabus_use_cases.publish_survey(data)
        return CreatedResourceOut(id=survey_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/student/surveys")
def list_student_sea_surveys(
    syllabus_use_cases: Annotated[SyllabusUseCases, Depends(get_syllabus_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*STUDENT_ROLES))],
) -> list[dict]:
    """List SEA tests available to the authenticated student."""

    return syllabus_use_cases.list_student_surveys(current_user.email, "sea")


@router.get("/surveys/{survey_id}/student")
def get_student_sea_survey(
    survey_id: int,
    syllabus_use_cases: Annotated[SyllabusUseCases, Depends(get_syllabus_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*STUDENT_ROLES))],
) -> dict:
    """Return one SEA test for the authenticated student."""

    try:
        return syllabus_use_cases.get_student_survey(survey_id, current_user.email, "sea")
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/surveys/{survey_id}/answers", response_model=SubmitAnswersOut)
def submit_student_sea_answers(
    survey_id: int,
    payload: StudentSurveySubmitIn,
    syllabus_use_cases: Annotated[SyllabusUseCases, Depends(get_syllabus_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*STUDENT_ROLES))],
) -> SubmitAnswersOut:
    """Submit one idempotent SEA test attempt for the authenticated student."""

    if current_user.email.lower() != payload.student_email.strip().lower():
        raise HTTPException(status_code=403, detail="Students can only submit their own answers.")
    try:
        inserted = syllabus_use_cases.submit_student_answers(
            survey_id, payload.group_id, current_user.email,
            [answer.model_dump() for answer in payload.answers], str(payload.submission_key), "sea"
        )
        return SubmitAnswersOut(inserted_answers=inserted)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/surveys/{survey_id}/reopen-requests", response_model=CreatedResourceOut, status_code=201)
def request_sea_reopening(
    survey_id: int,
    payload: StudentSurveyReopenRequestIn,
    syllabus_use_cases: Annotated[SyllabusUseCases, Depends(get_syllabus_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*STUDENT_ROLES))],
) -> CreatedResourceOut:
    """Request reopening for the authenticated student's submitted SEA attempt."""

    try:
        request_id = syllabus_use_cases.request_attempt_reopening(
            survey_id, payload.group_id, current_user.email, payload.reason, "sea"
        )
        return CreatedResourceOut(id=request_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/surveys/{survey_id}/groups/{group_id}/attempts")
def list_sea_attempts(
    survey_id: int,
    group_id: int,
    syllabus_use_cases: Annotated[SyllabusUseCases, Depends(get_syllabus_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles("Admin", "Docente SEA"))],
) -> list[dict]:
    """List SEA attempts only for the responsible SEA teacher or administrator."""

    try:
        return syllabus_use_cases.list_attempt_roster(survey_id, group_id, current_user.id)
    except ValueError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@router.put("/reopen-requests/{request_id}", response_model=ReopenStudentSurveyAttemptOut)
def decide_sea_reopening(
    request_id: int,
    payload: SurveyReopenDecisionIn,
    syllabus_use_cases: Annotated[SyllabusUseCases, Depends(get_syllabus_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles("Admin", "Docente SEA"))],
) -> ReopenStudentSurveyAttemptOut:
    """Approve or reject a SEA reopening request within the SEA teacher scope."""

    try:
        reopened = syllabus_use_cases.decide_reopening_request(
            request_id, payload.decision, payload.note, current_user.id
        )
        return ReopenStudentSurveyAttemptOut(reopened_answers=reopened)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/reports/{report_id}/excel")
def download_sea_excel_report(
    report_id: int,
    use_cases: Annotated[SeaUseCases, Depends(get_sea_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*SEA_CONSULT_ROLES))],
) -> Response:
    """Generate an official SEA Excel report from one stored report."""

    try:
        report = use_cases.get_report(report_id)
        _assert_report_scope(current_user, report["report"])
        content = use_cases.build_excel_report(report_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{_excel_filename(report["report"])}"'},
    )


@router.get("/reports/{report_id}/word")
def download_sea_word_report(
    report_id: int,
    use_cases: Annotated[SeaUseCases, Depends(get_sea_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*SEA_CONSULT_ROLES))],
    include_attachments: bool = Query(False, description="Download a ZIP with the Word report and scoped evidence files."),
) -> Response:
    """Generate an institutional SEA Word report or ZIP package."""

    try:
        report = use_cases.get_report(report_id)
        _assert_report_scope(current_user, report["report"])
        download = use_cases.build_word_report_download(report_id, include_attachments)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return Response(
        content=download.content,
        media_type=download.media_type,
        headers={"Content-Disposition": f'attachment; filename="{download.filename}"'},
    )


def _assert_report_scope(current_user: AuthUser, report: dict) -> None:
    """Ensure one SEA report belongs to the authenticated user's scope."""

    scoped_filters = apply_academic_scope(current_user, {}, module="sea")
    for key in ("responsible_user_id", "headquarter_id", "division_id", "faculty_id", "formation_level_id", "program_id"):
        expected = scoped_filters.get(key)
        if expected is not None and report.get(key) != expected:
            raise HTTPException(status_code=403, detail="You do not have permission to access this SEA report.")


def _excel_filename(report: dict) -> str:
    """Build a readable SEA Excel filename."""

    program = str(report.get("program_name") or "programa").lower()
    program = "".join(character if character.isalnum() else "-" for character in program).strip("-")
    period = report.get("academic_period") or f"{report.get('year', '')}-{report.get('period', '')}".strip("-")
    period_slug = str(period).lower().replace(" ", "-")
    return f"formato-sea-{program or 'programa'}-{period_slug}.xlsx"
