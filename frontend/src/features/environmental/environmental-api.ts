import {
  authenticatedDownload,
  authenticatedFormDataRequest,
  authenticatedRequest,
  type DownloadedFile,
} from "../../lib/api-client";
import type {
  EnvironmentalDashboard,
  EnvironmentalDashboardFilters,
  EnvironmentalFilterOptions,
  EnvironmentalRecordCreateRequest,
} from "../../types/environmental";

type CreatedResource = {
  id: number;
};

/**
 * Loads role-scoped Environmental filter options.
 *
 * @returns Available filter options for the authenticated user's scope.
 */
export function getEnvironmentalFilters(): Promise<EnvironmentalFilterOptions> {
  return authenticatedRequest<EnvironmentalFilterOptions>("/environmental/filters");
}

/**
 * Loads the Environmental dashboard with optional filters.
 *
 * @param filters - Dashboard filters selected by the user.
 * @returns KPI, distribution, and record data.
 */
export function getEnvironmentalDashboard(filters: EnvironmentalDashboardFilters): Promise<EnvironmentalDashboard> {
  return authenticatedRequest<EnvironmentalDashboard>(`/environmental/dashboard${toQueryString(filters)}`);
}

/**
 * Creates one environmental follow-up record for a group.
 *
 * @param payload - Environmental strategy and result data.
 * @returns Created record identifier.
 */
export function createEnvironmentalRecord(payload: EnvironmentalRecordCreateRequest): Promise<CreatedResource> {
  return authenticatedRequest<CreatedResource>("/environmental/records", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/**
 * Uploads an evidence file for an environmental record.
 *
 * @param recordId - Environmental record identifier.
 * @param file - Evidence file selected in the browser.
 * @returns Created evidence identifier.
 */
export function uploadEnvironmentalEvidence(recordId: number, file: File): Promise<CreatedResource> {
  const formData = new FormData();
  formData.set("file", file);
  return authenticatedFormDataRequest<CreatedResource>(`/environmental/records/${recordId}/evidence`, formData);
}

/**
 * Downloads the Environmental Word report for selected filters.
 *
 * @param filters - Report filters.
 * @param includeAttachments - Whether the backend should package evidence files in a ZIP.
 * @returns Generated Word file or ZIP package.
 */
export function downloadEnvironmentalWordReport(
  filters: EnvironmentalDashboardFilters,
  includeAttachments = false,
): Promise<DownloadedFile> {
  return authenticatedDownload(`/environmental/reports/word${toQueryString({ ...filters, include_attachments: includeAttachments })}`);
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
