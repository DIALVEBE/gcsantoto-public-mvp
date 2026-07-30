"""Pydantic schemas used by the HTTP API."""

from datetime import date
from uuid import UUID
from typing import Literal

from pydantic import BaseModel, Field


QuestionType = Literal["yes_no", "true_false", "single_choice", "multiple_choice"]
BankScope = Literal["global", "program"]


class AuthLoginIn(BaseModel):
    """Request schema for custom gcSantoto login."""

    identifier: str
    password: str


class AuthChangePasswordIn(BaseModel):
    """Request schema for authenticated password changes."""

    current_password: str
    new_password: str


class AuthRefreshIn(BaseModel):
    """Request schema to rotate a refresh token."""

    refresh_token: str


class AuthForgotPasswordIn(BaseModel):
    """Request schema for a password recovery email."""

    email: str = Field(min_length=5, max_length=255)


class AuthResetPasswordIn(BaseModel):
    """Request schema for consuming a password recovery token."""

    token: str = Field(min_length=32, max_length=512)
    new_password: str = Field(min_length=1, max_length=72)


class AuthMessageOut(BaseModel):
    """Generic message returned by public authentication workflows."""

    message: str


class AuthRoleOut(BaseModel):
    """Role assignment returned to the frontend session."""

    id: int
    assignment_id: int | None = None
    name: str
    department_id: int
    department_name: str
    department_parent_id: int | None = None
    department_type_id: int | None = None
    headquarter_id: int | None = None


class AuthUserOut(BaseModel):
    """Authenticated user profile returned to the frontend."""

    id: int
    email: str
    name: str
    document_number: str | None
    must_change_password: bool
    roles: list[AuthRoleOut]


class AuthSessionOut(BaseModel):
    """Authenticated session response with a JWT access token."""

    access_token: str
    refresh_token: str
    token_type: str
    expires_in: int
    refresh_expires_in: int
    must_change_password: bool
    user: AuthUserOut


class AnswerOptionIn(BaseModel):
    """Request schema for an answer option.

    Attributes:
        label: Human readable label.
        value: Stable stored value. Defaults to label when omitted by use case.
        display_order: Position inside the question.
    """

    label: str
    value: str | None = None
    display_order: int | None = None


class BankQuestionIn(BaseModel):
    """Request schema for a reusable bank question."""

    description: str
    question_type: QuestionType
    single_answer: bool | None = None
    display_order: int | None = None
    options: list[AnswerOptionIn] = Field(default_factory=list)


class BankCategoryIn(BaseModel):
    """Request schema for a question bank category."""

    name: str
    display_order: int | None = None
    questions: list[BankQuestionIn]


class QuestionBankCreateIn(BaseModel):
    """Request schema to create a syllabus question bank."""

    name: str
    description: str | None = None
    bank_scope: BankScope = "program"
    program_id: int | None = None
    creator_id: int | None = None
    categories: list[BankCategoryIn]


class ProgramBankSelectionIn(BaseModel):
    """Request schema to select the active bank used by one program."""

    program_id: int
    question_bank_id: int
    selected_by_user_id: int | None = None


class SurveyPublishIn(BaseModel):
    """Request schema to publish a survey from a question bank."""

    question_bank_id: int
    program_id: int
    title: str
    welcome: str | None = None
    year: int
    period: int
    start_date: date
    end_date: date
    creator_id: int | None = None


class SurveyUpdateIn(BaseModel):
    """Request schema to edit survey metadata without changing questions."""

    title: str
    welcome: str | None = None
    year: int
    period: int
    start_date: date
    end_date: date


class StudentSurveyQuery(BaseModel):
    """Query schema used to load a student survey."""

    email: str


class StudentAnswerIn(BaseModel):
    """Request schema for one answered question."""

    question_id: int
    values: list[str]


class StudentSurveySubmitIn(BaseModel):
    """Request schema to submit student answers."""

    student_email: str
    group_id: int
    answers: list[StudentAnswerIn]
    submission_key: UUID


class StudentSurveyReopenIn(BaseModel):
    """Request schema to reopen one student's survey attempt."""

    student_email: str
    group_id: int


class StudentSurveyReopenRequestIn(BaseModel):
    """Student reason for requesting one attempt reopening."""

    group_id: int
    reason: str = Field(min_length=10, max_length=2000)


class SurveyReopenDecisionIn(BaseModel):
    """Responsible-user decision for a pending reopening request."""

    decision: Literal["approved", "rejected"]
    note: str | None = Field(default=None, max_length=2000)


class EvidenceReviewDecisionIn(BaseModel):
    """Curricular leader decision for teacher-submitted evidence."""

    review_status: Literal["changes_requested", "rejected", "approved"]
    review_note: str | None = Field(default=None, max_length=2000)


class QuestionBankUpdateIn(BaseModel):
    """Request schema for safe question bank metadata updates."""

    name: str = Field(min_length=1, max_length=200)
    description: str | None = None


class GroupAnalysisIn(BaseModel):
    """Request schema for qualitative analysis used by reports."""

    group_id: int
    analysis: str
    student_comments: str | None = None


class SyllabusWeeklyTrackingIn(BaseModel):
    """Request schema for one semester syllabus tracking row.

    Attributes:
        year: Academic year.
        period: Academic period.
        group_id: Group tracked in the syllabus bitacora.
        week_number: Internal compatibility marker. The UI sends 1 for semester tracking.
        week_end_number: Internal compatibility marker. The UI sends 24 for semester tracking.
        completed: Whether the semester syllabus tracking was completed.
        compliance_percentage: Semester compliance percentage.
        strategies_used: Syllabus strategies or class activities used.
        deliverables: Deliverables associated with the syllabus.
        observation: Optional semester observation.
        created_by_user_id: User creating or updating the row.
    """

    year: int
    period: int
    group_id: int
    week_number: int
    week_end_number: int | None = None
    completed: bool = False
    compliance_percentage: float = 0
    strategies_used: str | None = None
    deliverables: str | None = None
    observation: str | None = None
    created_by_user_id: int | None = None


class SyllabusSubjectQualitativeIn(BaseModel):
    """Request schema for subject-level syllabus SWOT analysis."""

    year: int
    period: int
    group_id: int
    strengths: str | None = None
    weaknesses: str | None = None
    opportunities: str | None = None
    threats: str | None = None
    created_by_user_id: int


class SyllabusStructuralObservationIn(BaseModel):
    """Request schema for program-level syllabus structural observations."""

    year: int
    period: int
    program_id: int
    subject_id: int
    instrument_applied: bool = False
    offered_in_period: bool = True
    cohort_active: bool = True
    observation: str | None = None
    created_by_user_id: int


class DashboardFilters(BaseModel):
    """Optional filters supported by dashboards and reports."""

    survey_id: int | None = None
    year: int | None = None
    period: int | None = None
    headquarter_id: int | None = None
    division_id: int | None = None
    faculty_id: int | None = None
    formation_level_id: int | None = None
    program_id: int | None = None
    semester: int | None = None
    subject_id: int | None = None
    subject_modality_id: int | None = None
    group_id: int | None = None
    teacher_id: int | None = None
    category_id: int | None = None


class EnvironmentalRecordCreateIn(BaseModel):
    """Request schema to create an environmental follow-up record."""

    year: int
    period: int
    group_id: int
    teacher_id: int | None = None
    strategy: str
    sdg_id: int | None = None
    sdg_ids: list[int] = Field(default_factory=list)
    description: str | None = None
    obtained_results: str | None = None
    support_resource: str | None = None
    high_result: int
    medium_result: int
    low_result: int
    evidence: str | None = None


class EnvironmentalDashboardFilters(BaseModel):
    """Optional filters supported by environmental dashboards and reports."""

    year: int | None = None
    period: int | None = None
    cohort: int | None = None
    headquarter_id: int | None = None
    division_id: int | None = None
    faculty_id: int | None = None
    formation_level_id: int | None = None
    program_id: int | None = None
    semester: int | None = None
    subject_id: int | None = None
    group_id: int | None = None
    teacher_id: int | None = None
    sdg_id: int | None = None


class PedagogicalRecordCreateIn(BaseModel):
    """Request schema to create a pedagogical follow-up record."""

    year: int
    period: int
    group_id: int
    teacher_id: int | None = None
    strategy_id: int | None = None
    strategy_ids: list[int] = Field(default_factory=list)
    other_strategy_detail: str | None = None
    goal: str
    description: str
    population: int
    obtained_results: str | None = None
    support_resource: str | None = None
    high_result: int
    medium_result: int
    low_result: int
    evidence: str | None = None


class ClassroomProjectCreateIn(BaseModel):
    """Request schema to create a classroom project record."""

    year: int
    period: int
    group_id: int
    teacher_id: int | None = None
    project: str
    implementation: str
    high_result: int
    medium_result: int
    low_result: int
    evidence: str | None = None


class PedagogicalDashboardFilters(BaseModel):
    """Optional filters supported by pedagogical dashboards and reports."""

    year: int | None = None
    period: int | None = None
    cohort: int | None = None
    headquarter_id: int | None = None
    division_id: int | None = None
    faculty_id: int | None = None
    formation_level_id: int | None = None
    program_id: int | None = None
    semester: int | None = None
    subject_id: int | None = None
    group_id: int | None = None
    teacher_id: int | None = None
    strategy_id: int | None = None


class InternationalizationRecordCreateIn(BaseModel):
    """Request schema to create an internationalization follow-up record."""

    year: int
    period: int
    program_id: int | None = None
    group_id: int | None = None
    teacher_id: int | None = None
    category_id: int | None = None
    category_ids: list[int] = Field(default_factory=list)
    description: str
    obtained_results: str | None = None
    support_resource: str | None = None
    high_result: int
    medium_result: int
    low_result: int
    evidence: str | None = None


class InternationalizationDashboardFilters(BaseModel):
    """Optional filters supported by internationalization dashboards and reports."""

    year: int | None = None
    period: int | None = None
    cohort: int | None = None
    headquarter_id: int | None = None
    division_id: int | None = None
    faculty_id: int | None = None
    formation_level_id: int | None = None
    program_id: int | None = None
    semester: int | None = None
    subject_id: int | None = None
    group_id: int | None = None
    teacher_id: int | None = None
    category_id: int | None = None


class SaberProRecordCreateIn(BaseModel):
    """Request schema to create a Saber Pro follow-up record."""

    year: int
    period: int
    program_id: int | None = None
    group_id: int | None = None
    teacher_id: int | None = None
    description: str | None = None
    skill_id: int | None = None
    implemented: bool = True
    competences: str | None = None
    support_resource: str | None = None
    high_result: int | None = None
    medium_result: int | None = None
    low_result: int | None = None
    evidence: str | None = None


class SaberProDashboardFilters(BaseModel):
    """Optional filters supported by Saber Pro dashboards and reports."""

    year: int | None = None
    period: int | None = None
    cohort: int | None = None
    headquarter_id: int | None = None
    division_id: int | None = None
    faculty_id: int | None = None
    formation_level_id: int | None = None
    program_id: int | None = None
    semester: int | None = None
    subject_id: int | None = None
    group_id: int | None = None
    teacher_id: int | None = None
    skill_id: int | None = None


class InnovationRecordCreateIn(BaseModel):
    """Request schema to create an innovation follow-up record."""

    year: int
    period: int
    program_id: int | None = None
    group_id: int | None = None
    leader_id: int | None = None
    implemented: bool = True
    strategy: str | None = None
    description: str | None = None
    high_result: int | None = None
    medium_result: int | None = None
    low_result: int | None = None
    evidence: str | None = None


class InnovationDashboardFilters(BaseModel):
    """Optional filters supported by innovation dashboards and reports."""

    year: int | None = None
    period: int | None = None
    cohort: int | None = None
    headquarter_id: int | None = None
    division_id: int | None = None
    faculty_id: int | None = None
    formation_level_id: int | None = None
    program_id: int | None = None
    semester: int | None = None
    subject_id: int | None = None
    group_id: int | None = None
    responsible_id: int | None = None


class SeaMomentEntryIn(BaseModel):
    """Request schema for one official SEA moment row.

    Attributes:
        moment_type: SEA moment, using entry, permanence, or graduation.
        row_order: Optional position of the row inside the official format.
        profile: Entry, permanence, or graduation profile text.
        profile_skill: Skill or competence evaluated in the moment.
        instrument: Instrument used to collect or evaluate evidence.
        test_type: Test type used for graduation rows when applicable.
        indicator_type: Indicator classification used by the SEA format.
        indicator_formula: Formula used to calculate the indicator.
        expected_students: Expected students for entry indicators.
        evaluated_students: Evaluated students for entry indicators.
        indicator_value: Numeric indicator value when the row uses one.
        result: Result or finding reported by the program.
        baseline: Baseline used for comparison.
        achievement_percentage: Achievement percentage for graduation rows.
        achievement_level: Achievement level for graduation rows.
        insights: Analysis or conclusions from the result.
        pedagogical_decision: Pedagogical decision for entry rows.
        curricular_adjustment: Curricular adjustment for permanence rows.
        improvement_strategy: Improvement strategy for graduation rows.
        evidence_link: Institutional evidence URL or reference.
    """

    moment_type: Literal["entry", "permanence", "graduation"]
    row_order: int | None = None
    profile: str | None = None
    profile_skill: str | None = None
    instrument: str | None = None
    test_type: str | None = None
    indicator_type: str | None = None
    indicator_formula: str | None = None
    expected_students: int | None = None
    evaluated_students: int | None = None
    indicator_value: float | None = None
    result: str | None = None
    baseline: str | None = None
    achievement_percentage: float | None = None
    achievement_level: str | None = None
    insights: str | None = None
    pedagogical_decision: str | None = None
    curricular_adjustment: str | None = None
    improvement_strategy: str | None = None
    evidence_link: str | None = None


class SeaImprovementActionIn(BaseModel):
    """Request schema for one official SEA metaevaluation row.

    Attributes:
        moment_type: SEA moment impacted by the improvement action.
        row_order: Optional position inside the official metaevaluation sheet.
        impacted_competence: Competence or learning outcome impacted.
        key_finding: Main finding from the SEA analysis.
        gap_type: Type of gap identified by the program.
        improvement_action: Concrete improvement action to execute.
        intervention_level: Level where the action applies.
        responsible: Person or role responsible for execution.
        tracking_indicator: Indicator used to track the action.
        baseline: Starting point for the action.
        target: Expected target.
        verification_date: Date planned for verification.
        status: Action status.
        evidence_link: Institutional evidence URL or reference.
        global_improvement_indicator: Global indicator stated in the format.
    """

    moment_type: Literal["entry", "permanence", "graduation"]
    row_order: int | None = None
    impacted_competence: str | None = None
    key_finding: str | None = None
    gap_type: str | None = None
    improvement_action: str
    intervention_level: str | None = None
    responsible: str | None = None
    tracking_indicator: str | None = None
    baseline: str | None = None
    target: str | None = None
    verification_date: date | None = None
    status: Literal["completed", "in_progress", "pending"] = "pending"
    evidence_link: str | None = None
    global_improvement_indicator: str | None = None


class SeaReportUpsertIn(BaseModel):
    """Request schema to create or update an official SEA report.

    Attributes:
        year: Calendar or institutional year.
        period: Numeric academic period.
        academic_period: Official academic period label shown in the format.
        program_id: Program reported by the SEA teacher or responsible.
        study_plan_id: Curriculum plan whose entry profile guides the entry moment.
        responsible_user_id: User responsible for the SEA report.
        program_level: Program level rule, Pregrado or Posgrado.
        report_date: Date shown in the identification sheet.
        curriculum_committee_act_url: Link to the curriculum committee act.
        sea_test_question_bank_id: Optional question bank reused for SEA tests.
        sea_test_survey_id: Optional published SEA questionnaire or test.
        evaluation_observations: Notes about SEA evaluation.
        meta_conclusions: General metaevaluation conclusions.
        meta_observations: Additional metaevaluation observations.
        created_by_user_id: User creating or updating the report.
        moment_entries: Official rows for entry, permanence, and graduation.
        improvement_actions: Metaevaluation and improvement-plan rows.
    """

    year: int
    period: int
    academic_period: str
    program_id: int
    study_plan_id: int | None = None
    responsible_user_id: int | None = None
    program_level: Literal["Pregrado", "Posgrado"]
    report_date: date
    curriculum_committee_act_url: str | None = None
    sea_test_question_bank_id: int | None = None
    sea_test_survey_id: int | None = None
    evaluation_observations: str | None = None
    meta_conclusions: str | None = None
    meta_observations: str | None = None
    created_by_user_id: int
    moment_entries: list[SeaMomentEntryIn]
    improvement_actions: list[SeaImprovementActionIn] = Field(default_factory=list)


class StudyPlanEntryProfileIn(BaseModel):
    """Request schema to update the entry profile of a curriculum plan."""

    entry_profile: str | None = None


class SeaDashboardFilters(BaseModel):
    """Optional filters supported by SEA dashboards and reports."""

    year: int | None = None
    period: int | None = None
    headquarter_id: int | None = None
    division_id: int | None = None
    faculty_id: int | None = None
    formation_level_id: int | None = None
    program_id: int | None = None
    responsible_user_id: int | None = None
    program_level: Literal["Pregrado", "Posgrado"] | None = None


class CreatedResourceOut(BaseModel):
    """Response schema for created resources."""

    id: int


class SubmitAnswersOut(BaseModel):
    """Response schema for submitted answers."""

    inserted_answers: int


class ReopenStudentSurveyAttemptOut(BaseModel):
    """Response schema for reopened student survey attempts."""

    reopened_answers: int
