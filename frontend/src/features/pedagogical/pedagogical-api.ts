import {
  authenticatedDownload,
  authenticatedFormDataRequest,
  authenticatedRequest,
  type DownloadedFile,
} from "../../lib/api-client";
import type {
  ClassroomProjectCreateRequest,
  PedagogicalDashboard,
  PedagogicalDashboardFilters,
  PedagogicalFilterOptions,
  PedagogicalRecordCreateRequest,
  PedagogicalStrategy,
} from "../../types/pedagogical";

type CreatedResource = {
  id: number;
};

/**
 * Loads role-scoped Pedagogical filter options.
 *
 * @returns Available filter options for the authenticated user's scope.
 */
export function getPedagogicalFilters(): Promise<PedagogicalFilterOptions> {
  return authenticatedRequest<PedagogicalFilterOptions>("/pedagogical/filters");
}

/**
 * Loads the active pedagogical strategy catalog.
 *
 * @returns Strategy catalog items.
 */
export function listPedagogicalStrategies(): Promise<PedagogicalStrategy[]> {
  return authenticatedRequest<PedagogicalStrategy[]>("/pedagogical/strategies");
}

/**
 * Loads one pedagogical strategy detail.
 *
 * @param strategyId - Strategy identifier.
 * @returns Strategy detail.
 */
export function getPedagogicalStrategy(strategyId: number): Promise<PedagogicalStrategy> {
  return authenticatedRequest<PedagogicalStrategy>(`/pedagogical/strategies/${strategyId}`);
}

/**
 * Loads the Pedagogical dashboard with optional filters.
 *
 * @param filters - Dashboard filters selected by the user.
 * @returns KPI, distribution, strategy, and record data.
 */
export function getPedagogicalDashboard(filters: PedagogicalDashboardFilters): Promise<PedagogicalDashboard> {
  return authenticatedRequest<PedagogicalDashboard>(`/pedagogical/dashboard${toQueryString(filters)}`);
}

/**
 * Creates one pedagogical strategy follow-up record for a group.
 *
 * @param payload - Strategy application and result data.
 * @returns Created record identifier.
 */
export function createPedagogicalRecord(payload: PedagogicalRecordCreateRequest): Promise<CreatedResource> {
  return authenticatedRequest<CreatedResource>("/pedagogical/records", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/**
 * Creates one classroom project for a group.
 *
 * @param payload - Classroom project data.
 * @returns Created project identifier.
 */
export function createClassroomProject(payload: ClassroomProjectCreateRequest): Promise<CreatedResource> {
  return authenticatedRequest<CreatedResource>("/pedagogical/classroom-projects", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/**
 * Uploads an evidence file for a pedagogical record.
 *
 * @param recordId - Pedagogical record identifier.
 * @param file - Evidence file selected in the browser.
 * @returns Created evidence identifier.
 */
export function uploadPedagogicalEvidence(recordId: number, file: File): Promise<CreatedResource> {
  const formData = new FormData();
  formData.set("file", file);
  return authenticatedFormDataRequest<CreatedResource>(`/pedagogical/records/${recordId}/evidence`, formData);
}

/**
 * Uploads an evidence file for a classroom project.
 *
 * @param projectId - Classroom project identifier.
 * @param file - Evidence file selected in the browser.
 * @returns Created evidence identifier.
 */
export function uploadClassroomProjectEvidence(projectId: number, file: File): Promise<CreatedResource> {
  const formData = new FormData();
  formData.set("file", file);
  return authenticatedFormDataRequest<CreatedResource>(`/pedagogical/classroom-projects/${projectId}/evidence`, formData);
}

/**
 * Downloads the Pedagogical Word report for selected filters.
 *
 * @param filters - Report filters.
 * @param includeAttachments - Whether the backend should package evidence files in a ZIP.
 * @returns Generated Word file or ZIP package.
 */
export function downloadPedagogicalWordReport(
  filters: PedagogicalDashboardFilters,
  includeAttachments = false,
): Promise<DownloadedFile> {
  return authenticatedDownload(`/pedagogical/reports/word${toQueryString({ ...filters, include_attachments: includeAttachments })}`);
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
