export type TeacherSubmissionStatus = "without_evidence" | "pending_review" | "changes_requested" | "rejected" | "approved";

export type TeacherReviewSummary = {
  pending_review: number;
  changes_requested: number;
  rejected: number;
  approved: number;
  overall_status: TeacherSubmissionStatus;
};

export type TeacherSubmissionChange = {
  changed_at: string;
  changed_fields: string[];
  old_values: Record<string, unknown>;
  new_values: Record<string, unknown>;
};

export type TeacherSubmission = {
  owner_type: string;
  owner_id: number;
  year: number;
  period: number;
  created_at: string;
  updated_at: string;
  title: string;
  description: string | null;
  obtained_results: string | null;
  support_resource: string | null;
  competences: string | null;
  goal: string | null;
  evidence: string | null;
  high_result: number;
  medium_result: number;
  low_result: number;
  group_id: number | null;
  group_name: string | null;
  subject_name: string | null;
  program_name: string;
  review_summary: TeacherReviewSummary;
  latest_change: TeacherSubmissionChange | null;
};

export type TeacherSubmissionUpdate = {
  strategy?: string | null;
  goal?: string | null;
  description?: string | null;
  obtained_results?: string | null;
  support_resource?: string | null;
  competences?: string | null;
  evidence?: string | null;
  high_result?: number | null;
  medium_result?: number | null;
  low_result?: number | null;
};
