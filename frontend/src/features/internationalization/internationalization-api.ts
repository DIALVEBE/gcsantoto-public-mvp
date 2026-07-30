import {
  authenticatedDownload,
  authenticatedFormDataRequest,
  authenticatedRequest,
  type DownloadedFile,
} from "../../lib/api-client";
import type {
  InternationalizationCategory,
  InternationalizationDashboard,
  InternationalizationDashboardFilters,
  InternationalizationFilterOptions,
  InternationalizationRecordCreateRequest,
} from "../../types/internationalization";

type CreatedResource = {
  id: number;
};

/**
 * Loads role-scoped Internationalization filter options.
 *
 * @returns Available filter options for the authenticated user's scope.
 */
export function getInternationalizationFilters(): Promise<InternationalizationFilterOptions> {
  return authenticatedRequest<InternationalizationFilterOptions>("/internationalization/filters");
}

/**
 * Loads the active internationalization category catalog.
 *
 * @returns Internationalization categories available for selection.
 */
export function listInternationalizationCategories(): Promise<InternationalizationCategory[]> {
  return authenticatedRequest<InternationalizationCategory[]>("/internationalization/categories");
}

/**
 * Loads one internationalization category detail.
 *
 * @param categoryId - Category identifier.
 * @returns Category detail.
 */
export function getInternationalizationCategory(categoryId: number): Promise<InternationalizationCategory> {
  return authenticatedRequest<InternationalizationCategory>(`/internationalization/categories/${categoryId}`);
}

/**
 * Loads the Internationalization dashboard with optional filters.
 *
 * @param filters - Dashboard filters selected by the user.
 * @returns KPI, distribution, category, and record data.
 */
export function getInternationalizationDashboard(
  filters: InternationalizationDashboardFilters,
): Promise<InternationalizationDashboard> {
  return authenticatedRequest<InternationalizationDashboard>(`/internationalization/dashboard${toQueryString(filters)}`);
}

/**
 * Creates one internationalization follow-up record.
 *
 * @param payload - Category application and result data.
 * @returns Created record identifier.
 */
export function createInternationalizationRecord(
  payload: InternationalizationRecordCreateRequest,
): Promise<CreatedResource> {
  return authenticatedRequest<CreatedResource>("/internationalization/records", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/**
 * Uploads an evidence file for an internationalization record.
 *
 * @param recordId - Internationalization record identifier.
 * @param file - Evidence file selected in the browser.
 * @returns Created evidence identifier.
 */
export function uploadInternationalizationEvidence(recordId: number, file: File): Promise<CreatedResource> {
  const formData = new FormData();
  formData.set("file", file);
  return authenticatedFormDataRequest<CreatedResource>(`/internationalization/records/${recordId}/evidence`, formData);
}

/**
 * Downloads the Internationalization Word report for selected filters.
 *
 * @param filters - Report filters.
 * @param includeAttachments - Whether the backend should package evidence files in a ZIP.
 * @returns Generated Word file or ZIP package.
 */
export function downloadInternationalizationWordReport(
  filters: InternationalizationDashboardFilters,
  includeAttachments = false,
): Promise<DownloadedFile> {
  return authenticatedDownload(
    `/internationalization/reports/word${toQueryString({ ...filters, include_attachments: includeAttachments })}`,
  );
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
