import {
  authenticatedDownload,
  authenticatedFormDataRequest,
  authenticatedRequest,
  type DownloadedFile,
} from "../../lib/api-client";
import type {
  SaberProDashboard,
  SaberProDashboardFilters,
  SaberProFilterOptions,
  SaberProRecordCreateRequest,
  SaberProSkill,
} from "../../types/saber-pro";

type CreatedResource = {
  id: number;
};

/**
 * Loads role-scoped Saber Pro filter options.
 *
 * @returns Available filter options for the authenticated user's scope.
 */
export function getSaberProFilters(): Promise<SaberProFilterOptions> {
  return authenticatedRequest<SaberProFilterOptions>("/saber-pro/filters");
}

/**
 * Loads the active Saber Pro skill catalog.
 *
 * @returns Saber Pro skills available for optional classification.
 */
export function listSaberProSkills(): Promise<SaberProSkill[]> {
  return authenticatedRequest<SaberProSkill[]>("/saber-pro/skills");
}

/**
 * Loads one Saber Pro skill detail.
 *
 * @param skillId - Skill identifier.
 * @returns Skill detail.
 */
export function getSaberProSkill(skillId: number): Promise<SaberProSkill> {
  return authenticatedRequest<SaberProSkill>(`/saber-pro/skills/${skillId}`);
}

/**
 * Loads the Saber Pro dashboard with optional filters.
 *
 * @param filters - Dashboard filters selected by the user.
 * @returns KPI, distribution, skill, and record data.
 */
export function getSaberProDashboard(filters: SaberProDashboardFilters): Promise<SaberProDashboard> {
  return authenticatedRequest<SaberProDashboard>(`/saber-pro/dashboard${toQueryString(filters)}`);
}

/**
 * Creates one Saber Pro follow-up record.
 *
 * @param payload - Strategy and result data.
 * @returns Created record identifier.
 */
export function createSaberProRecord(payload: SaberProRecordCreateRequest): Promise<CreatedResource> {
  return authenticatedRequest<CreatedResource>("/saber-pro/records", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/**
 * Uploads an evidence file for a Saber Pro record.
 *
 * @param recordId - Saber Pro record identifier.
 * @param file - Evidence file selected in the browser.
 * @returns Created evidence identifier.
 */
export function uploadSaberProEvidence(recordId: number, file: File): Promise<CreatedResource> {
  const formData = new FormData();
  formData.set("file", file);
  return authenticatedFormDataRequest<CreatedResource>(`/saber-pro/records/${recordId}/evidence`, formData);
}

/**
 * Downloads the Saber Pro Word report for selected filters.
 *
 * @param filters - Report filters.
 * @param includeAttachments - Whether the backend should package evidence files in a ZIP.
 * @returns Generated Word file or ZIP package.
 */
export function downloadSaberProWordReport(
  filters: SaberProDashboardFilters,
  includeAttachments = false,
): Promise<DownloadedFile> {
  return authenticatedDownload(`/saber-pro/reports/word${toQueryString({ ...filters, include_attachments: includeAttachments })}`);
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
