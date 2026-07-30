import {
  authenticatedDownload,
  authenticatedFormDataRequest,
  authenticatedRequest,
  type DownloadedFile,
} from "../../lib/api-client";
import type {
  InnovationDashboard,
  InnovationDashboardFilters,
  InnovationFilterOptions,
  InnovationRecordCreateRequest,
} from "../../types/innovation";

type CreatedResource = {
  id: number;
};

/**
 * Loads role-scoped Innovation filter options.
 *
 * @returns Available filter options for the authenticated user's scope.
 */
export function getInnovationFilters(): Promise<InnovationFilterOptions> {
  return authenticatedRequest<InnovationFilterOptions>("/innovation/filters");
}

/**
 * Loads the Innovation dashboard with optional filters.
 *
 * @param filters - Dashboard filters selected by the user.
 * @returns KPI, distribution, initiative, and record data.
 */
export function getInnovationDashboard(filters: InnovationDashboardFilters): Promise<InnovationDashboard> {
  return authenticatedRequest<InnovationDashboard>(`/innovation/dashboard${toQueryString(filters)}`);
}

/**
 * Creates one entrepreneurship or innovation follow-up record.
 *
 * @param payload - Initiative and result data.
 * @returns Created record identifier.
 */
export function createInnovationRecord(payload: InnovationRecordCreateRequest): Promise<CreatedResource> {
  return authenticatedRequest<CreatedResource>("/innovation/records", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/**
 * Uploads an evidence file for an Innovation record.
 *
 * @param recordId - Innovation record identifier.
 * @param file - Evidence file selected in the browser.
 * @returns Created evidence identifier.
 */
export function uploadInnovationEvidence(recordId: number, file: File): Promise<CreatedResource> {
  const formData = new FormData();
  formData.set("file", file);
  return authenticatedFormDataRequest<CreatedResource>(`/innovation/records/${recordId}/evidence`, formData);
}

/**
 * Downloads the Innovation Word report for selected filters.
 *
 * @param filters - Report filters.
 * @param includeAttachments - Whether the backend should package evidence files in a ZIP.
 * @returns Generated Word file or ZIP package.
 */
export function downloadInnovationWordReport(
  filters: InnovationDashboardFilters,
  includeAttachments = false,
): Promise<DownloadedFile> {
  return authenticatedDownload(`/innovation/reports/word${toQueryString({ ...filters, include_attachments: includeAttachments })}`);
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
