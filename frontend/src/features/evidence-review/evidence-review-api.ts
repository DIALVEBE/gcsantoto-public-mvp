import { authenticatedDownload, authenticatedRequest, type DownloadedFile } from "../../lib/api-client";
import type { EvidenceReviewItem, EvidenceReviewStatus } from "../../types/evidence-review";
import type { AuthMessageResponse } from "../../types/auth";

export function listPendingEvidenceReviews(): Promise<EvidenceReviewItem[]> {
  return authenticatedRequest<EvidenceReviewItem[]>("/evidence-review/pending");
}

export function reviewEvidence(
  evidenceId: number,
  reviewStatus: Exclude<EvidenceReviewStatus, "pending_review">,
  reviewNote: string | null,
): Promise<AuthMessageResponse> {
  return authenticatedRequest<AuthMessageResponse>(`/evidence-review/evidence/${evidenceId}`, {
    method: "PATCH",
    body: JSON.stringify({ review_status: reviewStatus, review_note: reviewNote }),
  });
}

export function downloadEvidenceForReview(evidenceId: number): Promise<DownloadedFile> {
  return authenticatedDownload(`/evidence-review/evidence/${evidenceId}/download`);
}
