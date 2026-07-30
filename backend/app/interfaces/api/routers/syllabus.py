"""HTTP routes for the syllabus follow-up module."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response

from app.application.use_cases.syllabus import SyllabusUseCases
from app.domain.auth.entities import AuthUser
from app.interfaces.api.dependencies import (
    ACADEMIC_CONSULT_ROLES,
    STUDENT_ROLES,
    SYLLABUS_QUESTION_BANK_MANAGER_ROLES,
    SYLLABUS_MANAGER_ROLES,
    apply_academic_scope,
    get_syllabus_use_cases,
    require_roles,
    user_has_any_role,
)
from app.interfaces.api.schemas import (
    CreatedResourceOut,
    DashboardFilters,
    GroupAnalysisIn,
    ProgramBankSelectionIn,
    QuestionBankCreateIn,
    QuestionBankUpdateIn,
    ReopenStudentSurveyAttemptOut,
    SyllabusStructuralObservationIn,
    SyllabusSubjectQualitativeIn,
    SyllabusWeeklyTrackingIn,
    StudentSurveyReopenIn,
    StudentSurveyReopenRequestIn,
    SurveyReopenDecisionIn,
    StudentSurveySubmitIn,
    SubmitAnswersOut,
    SurveyPublishIn,
    SurveyUpdateIn,
)


router = APIRouter(prefix="/syllabus", tags=["Syllabus Follow-up"])


@router.post("/question-banks", response_model=CreatedResourceOut, status_code=201)
def create_question_bank(
    payload: QuestionBankCreateIn,
    use_cases: Annotated[SyllabusUseCases, Depends(get_syllabus_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*SYLLABUS_QUESTION_BANK_MANAGER_ROLES))],
) -> CreatedResourceOut:
    """Create the global reusable question bank for syllabus surveys."""

    try:
        data = payload.model_dump()
        data["creator_id"] = current_user.id
        bank_id = use_cases.create_question_bank(data)
        return CreatedResourceOut(id=bank_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/question-banks")
def list_question_banks(
    use_cases: Annotated[SyllabusUseCases, Depends(get_syllabus_use_cases)],
    _current_user: Annotated[AuthUser, Depends(require_roles(*ACADEMIC_CONSULT_ROLES))],
    program_id: int | None = None,
    include_global: bool = True,
) -> list[dict]:
    """List global and program-level question banks available for reuse."""

    banks = use_cases.list_question_banks(
        program_id=program_id,
        include_global=include_global,
    )
    return [bank for bank in banks if bank.get("bank_scope") == "global"]


@router.put("/question-banks/{bank_id}", response_model=CreatedResourceOut)
def update_question_bank(
    bank_id: int,
    payload: QuestionBankUpdateIn,
    use_cases: Annotated[SyllabusUseCases, Depends(get_syllabus_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*SYLLABUS_QUESTION_BANK_MANAGER_ROLES))],
) -> CreatedResourceOut:
    """Update question bank metadata without changing published questions."""

    try:
        updated_id = use_cases.update_question_bank(bank_id, payload.model_dump(), current_user.id)
        return CreatedResourceOut(id=updated_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/question-banks/{bank_id}", response_model=CreatedResourceOut)
def delete_question_bank(
    bank_id: int,
    use_cases: Annotated[SyllabusUseCases, Depends(get_syllabus_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*SYLLABUS_QUESTION_BANK_MANAGER_ROLES))],
) -> CreatedResourceOut:
    """Deactivate a question bank while preserving historical survey data."""

    try:
        deleted_id = use_cases.delete_question_bank(bank_id, current_user.id)
        return CreatedResourceOut(id=deleted_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/program-question-banks", response_model=CreatedResourceOut, status_code=201)
def select_program_question_bank(
    payload: ProgramBankSelectionIn,
    use_cases: Annotated[SyllabusUseCases, Depends(get_syllabus_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*SYLLABUS_MANAGER_ROLES))],
) -> CreatedResourceOut:
    """Select the active question bank used by a program."""

    try:
        selection_id = use_cases.select_program_question_bank(
            program_id=payload.program_id,
            question_bank_id=payload.question_bank_id,
            selected_by_user_id=current_user.id,
        )
        return CreatedResourceOut(id=selection_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/surveys/publish", response_model=CreatedResourceOut, status_code=201)
def publish_survey(
    payload: SurveyPublishIn,
    use_cases: Annotated[SyllabusUseCases, Depends(get_syllabus_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*SYLLABUS_MANAGER_ROLES))],
) -> CreatedResourceOut:
    """Publish a survey from a question bank and academic period."""

    try:
        data = payload.model_dump()
        data["creator_id"] = current_user.id
        survey_id = use_cases.publish_survey(data)
        return CreatedResourceOut(id=survey_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/surveys")
def list_surveys(
    use_cases: Annotated[SyllabusUseCases, Depends(get_syllabus_use_cases)],
    _current_user: Annotated[AuthUser, Depends(require_roles(*ACADEMIC_CONSULT_ROLES))],
    program_id: int | None = None,
) -> list[dict]:
    """List surveys, optionally filtered by program."""

    return use_cases.list_surveys(program_id=program_id)


@router.put("/surveys/{survey_id}", response_model=CreatedResourceOut)
def update_survey(
    survey_id: int,
    payload: SurveyUpdateIn,
    use_cases: Annotated[SyllabusUseCases, Depends(get_syllabus_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*SYLLABUS_MANAGER_ROLES))],
) -> CreatedResourceOut:
    """Update Syllabus survey metadata without modifying copied questions."""

    try:
        updated_id = use_cases.update_survey(
            survey_id=survey_id,
            data=payload.model_dump(),
            actor_id=current_user.id,
            survey_module="syllabus",
        )
        return CreatedResourceOut(id=updated_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/surveys/{survey_id}/unpublish", response_model=CreatedResourceOut)
def unpublish_survey(
    survey_id: int,
    use_cases: Annotated[SyllabusUseCases, Depends(get_syllabus_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*SYLLABUS_MANAGER_ROLES))],
) -> CreatedResourceOut:
    """Close a Syllabus survey so students no longer see it as available."""

    try:
        closed_id = use_cases.unpublish_survey(
            survey_id=survey_id,
            actor_id=current_user.id,
            survey_module="syllabus",
        )
        return CreatedResourceOut(id=closed_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/student/surveys")
def list_student_surveys(
    use_cases: Annotated[SyllabusUseCases, Depends(get_syllabus_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*STUDENT_ROLES))],
) -> list[dict]:
    """List published surveys available to the authenticated student."""

    return use_cases.list_student_surveys(student_email=current_user.email)


@router.get("/surveys/{survey_id}/student")
def get_student_survey(
    survey_id: int,
    use_cases: Annotated[SyllabusUseCases, Depends(get_syllabus_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*STUDENT_ROLES))],
    email: str = Query(..., description="Student institutional email."),
) -> dict:
    """Return survey questions and eligible groups for a student."""

    try:
        _assert_student_email_access(current_user, email)
        return use_cases.get_student_survey(survey_id=survey_id, student_email=email)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/surveys/{survey_id}/answers", response_model=SubmitAnswersOut)
def submit_student_answers(
    survey_id: int,
    payload: StudentSurveySubmitIn,
    use_cases: Annotated[SyllabusUseCases, Depends(get_syllabus_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*STUDENT_ROLES))],
) -> SubmitAnswersOut:
    """Submit student answers for a syllabus survey."""

    try:
        _assert_student_email_access(current_user, payload.student_email)
        inserted = use_cases.submit_student_answers(
            survey_id=survey_id,
            group_id=payload.group_id,
            student_email=payload.student_email,
            answers=[answer.model_dump() for answer in payload.answers],
            submission_key=str(payload.submission_key),
        )
        return SubmitAnswersOut(inserted_answers=inserted)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/surveys/{survey_id}/reopen-requests", response_model=CreatedResourceOut, status_code=201)
def request_syllabus_reopening(
    survey_id: int,
    payload: StudentSurveyReopenRequestIn,
    use_cases: Annotated[SyllabusUseCases, Depends(get_syllabus_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*STUDENT_ROLES))],
) -> CreatedResourceOut:
    """Allow a student to request reopening for one submitted Syllabus attempt."""

    try:
        request_id = use_cases.request_attempt_reopening(
            survey_id, payload.group_id, current_user.email, payload.reason, "syllabus"
        )
        return CreatedResourceOut(id=request_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/surveys/{survey_id}/groups/{group_id}/attempts")
def list_syllabus_attempts(
    survey_id: int,
    group_id: int,
    use_cases: Annotated[SyllabusUseCases, Depends(get_syllabus_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*SYLLABUS_MANAGER_ROLES))],
) -> list[dict]:
    """List enrolled students and attempt states for a responsible Syllabus user."""

    try:
        return use_cases.list_attempt_roster(survey_id, group_id, current_user.id)
    except ValueError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@router.put("/reopen-requests/{request_id}", response_model=ReopenStudentSurveyAttemptOut)
def decide_syllabus_reopening(
    request_id: int,
    payload: SurveyReopenDecisionIn,
    use_cases: Annotated[SyllabusUseCases, Depends(get_syllabus_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*SYLLABUS_MANAGER_ROLES))],
) -> ReopenStudentSurveyAttemptOut:
    """Approve or reject a Syllabus reopening request within responsible scope."""

    try:
        reopened = use_cases.decide_reopening_request(
            request_id, payload.decision, payload.note, current_user.id
        )
        return ReopenStudentSurveyAttemptOut(reopened_answers=reopened)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/surveys/{survey_id}/answers/reopen", response_model=ReopenStudentSurveyAttemptOut)
def reopen_student_survey_attempt(
    survey_id: int,
    payload: StudentSurveyReopenIn,
    use_cases: Annotated[SyllabusUseCases, Depends(get_syllabus_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*SYLLABUS_MANAGER_ROLES))],
) -> ReopenStudentSurveyAttemptOut:
    """Reopen one student's active survey attempt through a support action."""

    try:
        reopened = use_cases.reopen_student_survey_attempt(
            survey_id=survey_id,
            group_id=payload.group_id,
            student_email=payload.student_email,
            reopened_by_user_id=current_user.id,
        )
        return ReopenStudentSurveyAttemptOut(reopened_answers=reopened)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.put("/surveys/{survey_id}/analysis", response_model=CreatedResourceOut)
def save_group_analysis(
    survey_id: int,
    payload: GroupAnalysisIn,
    use_cases: Annotated[SyllabusUseCases, Depends(get_syllabus_use_cases)],
    _current_user: Annotated[AuthUser, Depends(require_roles(*SYLLABUS_MANAGER_ROLES))],
) -> CreatedResourceOut:
    """Save qualitative analysis for one survey group."""

    try:
        analysis_id = use_cases.save_group_analysis(
            survey_id=survey_id,
            group_id=payload.group_id,
            analysis=payload.analysis,
            student_comments=payload.student_comments,
        )
        return CreatedResourceOut(id=analysis_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/tracking/weeks", response_model=CreatedResourceOut, status_code=201)
def upsert_weekly_tracking(
    payload: SyllabusWeeklyTrackingIn,
    use_cases: Annotated[SyllabusUseCases, Depends(get_syllabus_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*SYLLABUS_MANAGER_ROLES))],
) -> CreatedResourceOut:
    """Create or update one weekly syllabus tracking row."""

    try:
        data = payload.model_dump()
        data["created_by_user_id"] = current_user.id
        tracking_id = use_cases.upsert_weekly_tracking(data)
        return CreatedResourceOut(id=tracking_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/tracking/qualitative", response_model=CreatedResourceOut, status_code=201)
def upsert_subject_qualitative(
    payload: SyllabusSubjectQualitativeIn,
    use_cases: Annotated[SyllabusUseCases, Depends(get_syllabus_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*SYLLABUS_MANAGER_ROLES))],
) -> CreatedResourceOut:
    """Create or update subject-level syllabus SWOT analysis."""

    try:
        data = payload.model_dump()
        data["created_by_user_id"] = current_user.id
        qualitative_id = use_cases.upsert_subject_qualitative(data)
        return CreatedResourceOut(id=qualitative_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/tracking/structural-observations", response_model=CreatedResourceOut, status_code=201)
def upsert_structural_observation(
    payload: SyllabusStructuralObservationIn,
    use_cases: Annotated[SyllabusUseCases, Depends(get_syllabus_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*SYLLABUS_MANAGER_ROLES))],
) -> CreatedResourceOut:
    """Create or update a program-level syllabus structural observation."""

    try:
        data = payload.model_dump()
        data["created_by_user_id"] = current_user.id
        observation_id = use_cases.upsert_structural_observation(data)
        return CreatedResourceOut(id=observation_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/tracking/report")
def get_tracking_report(
    use_cases: Annotated[SyllabusUseCases, Depends(get_syllabus_use_cases)],
    filters: Annotated[DashboardFilters, Query()],
    current_user: Annotated[AuthUser, Depends(require_roles(*ACADEMIC_CONSULT_ROLES))],
) -> dict:
    """Return syllabus bitacora data for institutional reports."""

    scoped_filters = apply_academic_scope(current_user, filters.model_dump(exclude_none=True))
    return use_cases.get_tracking_report(scoped_filters)


@router.get("/dashboard")
def get_dashboard(
    use_cases: Annotated[SyllabusUseCases, Depends(get_syllabus_use_cases)],
    filters: Annotated[DashboardFilters, Query()],
    current_user: Annotated[AuthUser, Depends(require_roles(*ACADEMIC_CONSULT_ROLES))],
) -> dict:
    """Return KPI and stacked-bar data for the syllabus dashboard."""

    scoped_filters = apply_academic_scope(current_user, filters.model_dump(exclude_none=True))
    return use_cases.get_dashboard(scoped_filters)


@router.get("/filters")
def get_filter_options(
    use_cases: Annotated[SyllabusUseCases, Depends(get_syllabus_use_cases)],
    current_user: Annotated[AuthUser, Depends(require_roles(*ACADEMIC_CONSULT_ROLES))],
) -> dict:
    """Return selectable filter values for dashboard and reports."""

    scoped_filters = apply_academic_scope(current_user, {})
    return use_cases.get_filter_options(scoped_filters)


@router.get("/reports/word")
def download_word_report(
    use_cases: Annotated[SyllabusUseCases, Depends(get_syllabus_use_cases)],
    filters: Annotated[DashboardFilters, Depends()],
    current_user: Annotated[AuthUser, Depends(require_roles(*ACADEMIC_CONSULT_ROLES))],
    include_attachments: bool = Query(False, description="Download a ZIP with the Word report and scoped evidence files."),
) -> Response:
    """Generate a Word report or a ZIP package with evidence attachments."""

    scoped_filters = apply_academic_scope(current_user, filters.model_dump(exclude_none=True))
    download = use_cases.build_report_download(scoped_filters, include_attachments)
    return Response(
        content=download.content,
        media_type=download.media_type,
        headers={"Content-Disposition": f'attachment; filename="{download.filename}"'},
    )


def _assert_student_email_access(current_user: AuthUser, requested_email: str) -> None:
    """Ensure students can only load or answer surveys with their own email."""

    if user_has_any_role(current_user, {"Admin"}):
        return
    if current_user.email.lower() != requested_email.strip().lower():
        raise HTTPException(status_code=403, detail="Students can only answer their own surveys.")
