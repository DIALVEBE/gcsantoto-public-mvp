import { authenticatedDownload, authenticatedRequest, type DownloadedFile } from "../../lib/api-client";
import type {
  QuestionBankCreateRequest,
  QuestionBankSummary,
  StudentSurvey,
  StudentSurveyReopenResult,
  StudentSurveySubmitResult,
  SurveyAttemptRosterRow,
  SurveySummary,
  SyllabusDashboard,
  SyllabusDashboardFilters,
  SyllabusFilterOptions,
} from "../../types/syllabus";

type CreatedResource = {
  id: number;
};

/**
 * Loads role-scoped Syllabus filter options.
 *
 * @returns Available filter options for the authenticated user's scope.
 */
export function getSyllabusFilters(): Promise<SyllabusFilterOptions> {
  return authenticatedRequest<SyllabusFilterOptions>("/syllabus/filters");
}

/**
 * Loads the Syllabus dashboard with optional filters.
 *
 * @param filters - Dashboard filters selected by the user.
 * @returns KPI, chart, and report data.
 */
export function getSyllabusDashboard(filters: SyllabusDashboardFilters): Promise<SyllabusDashboard> {
  return authenticatedRequest<SyllabusDashboard>(`/syllabus/dashboard${toQueryString(filters)}`);
}

/**
 * Lists question banks available for a program or global reuse.
 *
 * @param programId - Optional program identifier.
 * @returns Question bank summaries.
 */
export function listQuestionBanks(programId?: number): Promise<QuestionBankSummary[]> {
  const params = new URLSearchParams({ include_global: "true" });
  if (programId) {
    params.set("program_id", String(programId));
  }
  return authenticatedRequest<QuestionBankSummary[]>(`/syllabus/question-banks?${params.toString()}`);
}

/**
 * Creates a reusable Syllabus question bank.
 *
 * @param payload - Question bank definition.
 * @returns Created bank identifier.
 */
export function createQuestionBank(payload: QuestionBankCreateRequest): Promise<CreatedResource> {
  return authenticatedRequest<CreatedResource>("/syllabus/question-banks", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/**
 * Updates editable metadata for a Syllabus question bank.
 *
 * @param bankId - Question bank identifier.
 * @param payload - Editable bank metadata.
 * @returns Updated bank identifier.
 */
export function updateQuestionBank(bankId: number, payload: { name: string; description: string | null }): Promise<CreatedResource> {
  return authenticatedRequest<CreatedResource>(`/syllabus/question-banks/${bankId}`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

/**
 * Deactivates a Syllabus question bank so it is no longer selectable.
 *
 * @param bankId - Question bank identifier.
 * @returns Deleted bank identifier.
 */
export function deleteQuestionBank(bankId: number): Promise<CreatedResource> {
  return authenticatedRequest<CreatedResource>(`/syllabus/question-banks/${bankId}`, {
    method: "DELETE",
  });
}

/**
 * Selects the active question bank for one program.
 *
 * @param payload - Program and question bank identifiers.
 * @returns Created selection identifier.
 */
export function selectProgramQuestionBank(payload: {
  program_id: number;
  question_bank_id: number;
  selected_by_user_id: number;
}): Promise<CreatedResource> {
  return authenticatedRequest<CreatedResource>("/syllabus/program-question-banks", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/**
 * Publishes one Syllabus survey for an academic period.
 *
 * @param payload - Survey publication data.
 * @returns Created survey identifier.
 */
export function publishSurvey(payload: {
  question_bank_id: number;
  program_id: number;
  title: string;
  welcome?: string | null;
  year: number;
  period: number;
  start_date: string;
  end_date: string;
  creator_id: number;
}): Promise<CreatedResource> {
  return authenticatedRequest<CreatedResource>("/syllabus/surveys/publish", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/**
 * Updates editable metadata for a Syllabus survey.
 *
 * @param surveyId - Survey identifier.
 * @param payload - Editable survey metadata.
 * @returns Updated survey identifier.
 */
export function updateSurvey(
  surveyId: number,
  payload: {
    title: string;
    welcome?: string | null;
    year: number;
    period: number;
    start_date: string;
    end_date: string;
  },
): Promise<CreatedResource> {
  return authenticatedRequest<CreatedResource>(`/syllabus/surveys/${surveyId}`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

/**
 * Closes a Syllabus survey so it stops appearing to students.
 *
 * @param surveyId - Survey identifier.
 * @returns Closed survey identifier.
 */
export function unpublishSurvey(surveyId: number): Promise<CreatedResource> {
  return authenticatedRequest<CreatedResource>(`/syllabus/surveys/${surveyId}/unpublish`, {
    method: "POST",
  });
}

/**
 * Lists surveys, optionally scoped to a program.
 *
 * @param programId - Optional program identifier.
 * @returns Survey summaries.
 */
export function listSurveys(programId?: number): Promise<SurveySummary[]> {
  return authenticatedRequest<SurveySummary[]>(`/syllabus/surveys${toQueryString({ program_id: programId })}`);
}

/**
 * Lists published surveys available to the authenticated student.
 *
 * @returns Student-eligible survey summaries.
 */
export function listStudentSurveys(module: "syllabus" | "sea" = "syllabus"): Promise<SurveySummary[]> {
  return authenticatedRequest<SurveySummary[]>(`/${module}/student/surveys`);
}

/**
 * Loads one student-facing survey with eligible groups and questions.
 *
 * @param surveyId - Published survey identifier.
 * @param email - Authenticated student email.
 * @returns Student survey payload.
 */
export function getStudentSurvey(
  surveyId: number, email: string, module: "syllabus" | "sea" = "syllabus",
): Promise<StudentSurvey> {
  const query = module === "syllabus" ? toQueryString({ email }) : "";
  return authenticatedRequest<StudentSurvey>(`/${module}/surveys/${surveyId}/student${query}`);
}

/**
 * Submits student answers for one survey and group.
 *
 * @param surveyId - Published survey identifier.
 * @param payload - Student answer payload.
 * @returns Number of inserted answer rows.
 */
export function submitStudentSurveyAnswers(
  surveyId: number,
  payload: { student_email: string; group_id: number; submission_key: string; answers: Array<{ question_id: number; values: string[] }> },
  module: "syllabus" | "sea" = "syllabus",
): Promise<StudentSurveySubmitResult> {
  return authenticatedRequest<StudentSurveySubmitResult>(`/${module}/surveys/${surveyId}/answers`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/** Requests one reopening without granting the student permission to reopen it. */
export function requestSurveyReopening(
  surveyId: number, groupId: number, reason: string, module: "syllabus" | "sea" = "syllabus",
): Promise<CreatedResource> {
  return authenticatedRequest<CreatedResource>(`/${module}/surveys/${surveyId}/reopen-requests`, {
    method: "POST",
    body: JSON.stringify({ group_id: groupId, reason }),
  });
}

/** Loads enrollment and attempt state for one survey group. */
export function listSurveyAttemptRoster(
  surveyId: number, groupId: number, module: "syllabus" | "sea" = "syllabus",
): Promise<SurveyAttemptRosterRow[]> {
  return authenticatedRequest<SurveyAttemptRosterRow[]>(`/${module}/surveys/${surveyId}/groups/${groupId}/attempts`);
}

/** Approves or rejects one reopening request. */
export function decideSurveyReopening(
  requestId: number, decision: "approved" | "rejected", note: string | null,
  module: "syllabus" | "sea" = "syllabus",
): Promise<StudentSurveyReopenResult> {
  return authenticatedRequest<StudentSurveyReopenResult>(`/${module}/reopen-requests/${requestId}`, {
    method: "PUT",
    body: JSON.stringify({ decision, note }),
  });
}

/**
 * Reopens one student's answered survey attempt through an authorized support action.
 *
 * @param surveyId - Published survey identifier.
 * @param payload - Student email and group to reopen.
 * @returns Number of answer rows reopened.
 */
export function reopenStudentSurveyAttempt(
  surveyId: number,
  payload: { student_email: string; group_id: number },
): Promise<StudentSurveyReopenResult> {
  return authenticatedRequest<StudentSurveyReopenResult>(`/syllabus/surveys/${surveyId}/answers/reopen`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/**
 * Saves qualitative analysis for one survey group.
 *
 * @param surveyId - Survey identifier.
 * @param payload - Group analysis text.
 * @returns Saved analysis identifier.
 */
export function saveGroupAnalysis(
  surveyId: number,
  payload: { group_id: number; analysis: string; student_comments?: string | null },
): Promise<CreatedResource> {
  return authenticatedRequest<CreatedResource>(`/syllabus/surveys/${surveyId}/analysis`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

/**
 * Creates or updates one weekly tracking row.
 *
 * @param payload - Weekly Syllabus tracking data.
 * @returns Saved tracking row identifier.
 */
export function saveWeeklyTracking(payload: {
  year: number;
  period: number;
  group_id: number;
  week_number: number;
  week_end_number?: number | null;
  completed: boolean;
  compliance_percentage: number;
  strategies_used?: string | null;
  deliverables?: string | null;
  observation?: string | null;
  created_by_user_id: number;
}): Promise<CreatedResource> {
  return authenticatedRequest<CreatedResource>("/syllabus/tracking/weeks", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/**
 * Creates or updates one subject-level SWOT row.
 *
 * @param payload - Qualitative SWOT payload.
 * @returns Saved qualitative row identifier.
 */
export function saveSubjectQualitative(payload: {
  year: number;
  period: number;
  group_id: number;
  strengths?: string | null;
  weaknesses?: string | null;
  opportunities?: string | null;
  threats?: string | null;
  created_by_user_id: number;
}): Promise<CreatedResource> {
  return authenticatedRequest<CreatedResource>("/syllabus/tracking/qualitative", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/**
 * Creates or updates one structural observation row.
 *
 * @param payload - Program and subject observation payload.
 * @returns Saved structural observation identifier.
 */
export function saveStructuralObservation(payload: {
  year: number;
  period: number;
  program_id: number;
  subject_id: number;
  instrument_applied: boolean;
  offered_in_period: boolean;
  cohort_active: boolean;
  observation?: string | null;
  created_by_user_id: number;
}): Promise<CreatedResource> {
  return authenticatedRequest<CreatedResource>("/syllabus/tracking/structural-observations", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/**
 * Downloads the Syllabus Word report for selected filters.
 *
 * @param filters - Report filters.
 * @param includeAttachments - Whether the backend should package evidence files in a ZIP.
 * @returns Generated Word file or ZIP package.
 */
export function downloadSyllabusWordReport(
  filters: SyllabusDashboardFilters,
  includeAttachments = false,
): Promise<DownloadedFile> {
  return authenticatedDownload(`/syllabus/reports/word${toQueryString({ ...filters, include_attachments: includeAttachments })}`);
}

/**
 * Converts a filter object into a backend query string.
 *
 * @param filters - Optional filters to serialize.
 * @returns A query string starting with `?`, or an empty string.
 */
function toQueryString(filters: Record<string, string | number | boolean | undefined | null>): string {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(filters)) {
    if (value !== undefined && value !== null && value !== "") {
      params.set(key, String(value));
    }
  }
  const query = params.toString();
  return query ? `?${query}` : "";
}
