import { authenticatedRequest } from "../../lib/api-client";
import type { AuthMessageResponse } from "../../types/auth";
import type { TeacherSubmission, TeacherSubmissionUpdate } from "../../types/teacher-submissions";

export function listMyTeacherSubmissions(): Promise<TeacherSubmission[]> {
  return authenticatedRequest<TeacherSubmission[]>("/teacher-submissions/mine");
}

export function updateMyTeacherSubmission(
  ownerType: string,
  ownerId: number,
  payload: TeacherSubmissionUpdate,
): Promise<AuthMessageResponse> {
  return authenticatedRequest<AuthMessageResponse>(`/teacher-submissions/${ownerType}/${ownerId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}
