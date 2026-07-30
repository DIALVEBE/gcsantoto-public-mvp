import {
  authenticatedDownload,
  authenticatedFormDataRequest,
  authenticatedRequest,
  type DownloadedFile,
} from "../../lib/api-client";
import type {
  QuestionBankCreateRequest,
  QuestionBankSummary,
  SurveySummary,
} from "../../types/syllabus";
import type {
  SeaDashboard,
  SeaDashboardFilters,
  SeaFilterOptions,
  SeaReportDetail,
  SeaReportUpsertRequest,
} from "../../types/sea";

type CreatedResource = {
  id: number;
};

export type StudyPlanEntryProfile = {
  id: number;
  name: string;
  program_id: number;
  program_name: string;
  entry_profile: string | null;
};

/**
 * Loads role-scoped SEA filter options.
 *
 * @returns Available filter options for the authenticated user's scope.
 */
export function getSeaFilters(): Promise<SeaFilterOptions> {
  return authenticatedRequest<SeaFilterOptions>("/sea/filters");
}

/**
 * Loads the SEA dashboard with optional filters.
 *
 * @param filters - Dashboard filters selected by the user.
 * @returns KPI and report list data.
 */
export function getSeaDashboard(filters: SeaDashboardFilters): Promise<SeaDashboard> {
  return authenticatedRequest<SeaDashboard>(`/sea/dashboard${toQueryString(filters)}`);
}

/**
 * Loads one full SEA report.
 *
 * @param reportId - SEA report identifier.
 * @returns Report header, moment rows, improvement actions, and evidence.
 */
export function getSeaReport(reportId: number): Promise<SeaReportDetail> {
  return authenticatedRequest<SeaReportDetail>(`/sea/reports/${reportId}`);
}

/**
 * Loads the entry profile for one study plan.
 *
 * @param studyPlanId - Study plan identifier.
 * @returns Study-plan entry profile data.
 */
export function getStudyPlanEntryProfile(studyPlanId: number): Promise<StudyPlanEntryProfile> {
  return authenticatedRequest<StudyPlanEntryProfile>(`/sea/study-plans/${studyPlanId}/entry-profile`);
}

/**
 * Updates the entry profile for one study plan.
 *
 * @param studyPlanId - Study plan identifier.
 * @param entryProfile - Entry profile text, or null to clear it.
 * @returns Updated study-plan entry profile data.
 */
export function updateStudyPlanEntryProfile(studyPlanId: number, entryProfile: string | null): Promise<StudyPlanEntryProfile> {
  return authenticatedRequest<StudyPlanEntryProfile>(`/sea/study-plans/${studyPlanId}/entry-profile`, {
    method: "PUT",
    body: JSON.stringify({ entry_profile: entryProfile }),
  });
}

/**
 * Creates or updates one SEA report.
 *
 * @param payload - SEA report data grouped by official sections.
 * @returns Created or updated report identifier.
 */
export function upsertSeaReport(payload: SeaReportUpsertRequest): Promise<CreatedResource> {
  return authenticatedRequest<CreatedResource>("/sea/reports", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/**
 * Uploads an evidence file for a SEA report.
 *
 * @param reportId - SEA report identifier.
 * @param file - Evidence file selected in the browser.
 * @returns Created evidence identifier.
 */
export function uploadSeaEvidence(reportId: number, file: File): Promise<CreatedResource> {
  const formData = new FormData();
  formData.set("file", file);
  return authenticatedFormDataRequest<CreatedResource>(`/sea/reports/${reportId}/evidence`, formData);
}

/**
 * Downloads the official SEA Excel format.
 *
 * @param reportId - SEA report identifier.
 * @returns Generated Excel file.
 */
export function downloadSeaExcelReport(reportId: number): Promise<DownloadedFile> {
  return authenticatedDownload(`/sea/reports/${reportId}/excel`);
}

/**
 * Downloads the institutional SEA Word report.
 *
 * @param reportId - SEA report identifier.
 * @param includeAttachments - Whether the backend should package evidence files in a ZIP.
 * @returns Generated Word file or ZIP package.
 */
export function downloadSeaWordReport(reportId: number, includeAttachments = false): Promise<DownloadedFile> {
  return authenticatedDownload(`/sea/reports/${reportId}/word${toQueryString({ include_attachments: includeAttachments })}`);
}

/**
 * Lists SEA reusable question banks.
 *
 * @param programId - Optional program identifier.
 * @returns Question bank summaries.
 */
export function listSeaQuestionBanks(programId?: number): Promise<QuestionBankSummary[]> {
  return authenticatedRequest<QuestionBankSummary[]>(
    `/sea/question-banks${toQueryString({ program_id: programId, include_global: true })}`,
  );
}

/**
 * Creates a SEA question bank using the shared survey-bank engine.
 *
 * @param payload - Question bank definition.
 * @returns Created question bank identifier.
 */
export function createSeaQuestionBank(payload: QuestionBankCreateRequest): Promise<CreatedResource> {
  return authenticatedRequest<CreatedResource>("/sea/question-banks", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/**
 * Lists surveys that can be associated with a SEA report.
 *
 * @param programId - Optional program identifier.
 * @returns Survey summaries.
 */
export function listSeaSurveys(programId?: number): Promise<SurveySummary[]> {
  return authenticatedRequest<SurveySummary[]>(`/sea/surveys${toQueryString({ program_id: programId })}`);
}

/**
 * Publishes one SEA questionnaire from a reusable question bank.
 *
 * @param payload - Publication data.
 * @returns Created survey identifier.
 */
export function publishSeaSurvey(payload: {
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
  return authenticatedRequest<CreatedResource>("/sea/surveys/publish", {
    method: "POST",
    body: JSON.stringify(payload),
  });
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
