/**
 * Shared option item used by scoped environmental filter dropdowns.
 */
export type EnvironmentalFilterOption = {
  id: number;
  name: string;
  semester?: number;
  year?: number;
  period?: number;
  subject_id?: number;
  subject_name?: string;
  program_id?: number;
  program_name?: string;
  teacher_id?: number;
  teacher_name?: string;
};

/**
 * Environmental filter catalogs returned by the backend.
 */
export type EnvironmentalFilterOptions = {
  headquarters: EnvironmentalFilterOption[];
  divisions: EnvironmentalFilterOption[];
  faculties: EnvironmentalFilterOption[];
  formation_levels: EnvironmentalFilterOption[];
  programs: EnvironmentalFilterOption[];
  subjects: EnvironmentalFilterOption[];
  groups: EnvironmentalFilterOption[];
  teachers: EnvironmentalFilterOption[];
  sdgs: EnvironmentalFilterOption[];
};

/**
 * Dashboard query filters supported by the Environmental backend.
 */
export type EnvironmentalDashboardFilters = {
  year?: number;
  period?: number;
  headquarter_id?: number;
  division_id?: number;
  faculty_id?: number;
  formation_level_id?: number;
  program_id?: number;
  semester?: number;
  subject_id?: number;
  group_id?: number;
  teacher_id?: number;
  sdg_id?: number;
};

/**
 * Evidence file metadata returned by dashboards and reports.
 */
export type EvidenceFileSummary = {
  original_filename: string;
  storage_path?: string;
  content_type?: string | null;
  file_size?: number | null;
  review_status?: "pending_review" | "changes_requested" | "rejected" | "approved";
  review_note?: string | null;
  reviewed_at?: string | null;
  reviewed_by_user_id?: number | null;
};

/**
 * One environmental record row returned by the dashboard.
 */
export type EnvironmentalRecord = {
  id: number;
  year: number;
  period: number;
  strategy: string;
  description: string | null;
  obtained_results: string | null;
  support_resource: string | null;
  high_result: number;
  medium_result: number;
  low_result: number;
  evidence: string | null;
  sdg_name: string;
  sdg_names?: string;
  group_id: number;
  group_name: string;
  subject_id: number;
  subject_name: string;
  semester: number;
  teacher_id: number;
  teacher_name: string;
  program_id: number;
  program_name: string;
  faculty_id: number;
  faculty_name: string;
  division_id?: number | null;
  division_name?: string | null;
  headquarter_id: number;
  headquarter_name: string;
  evidence_files_count: number;
  evidence_files: EvidenceFileSummary[];
};

/**
 * Dashboard payload returned by the Environmental backend.
 */
export type EnvironmentalDashboard = {
  filters: EnvironmentalDashboardFilters;
  report_context?: {
    program_name?: string | null;
    faculty_name?: string | null;
    division_name?: string | null;
    headquarter_name?: string | null;
    year?: number | null;
    period?: number | null;
  };
  kpis: {
    records_count: number;
    groups_count: number;
    teachers_count: number;
    subjects_count: number;
    evidence_count: number;
  };
  result_distribution: {
    high: number;
    medium: number;
    low: number;
  };
  records: EnvironmentalRecord[];
};

/**
 * Request payload used to create one environmental record.
 */
export type EnvironmentalRecordCreateRequest = {
  year: number;
  period: number;
  group_id: number;
  teacher_id?: number | null;
  strategy: string;
  sdg_id?: number | null;
  sdg_ids: number[];
  description?: string | null;
  obtained_results?: string | null;
  support_resource?: string | null;
  high_result: number;
  medium_result: number;
  low_result: number;
  evidence?: string | null;
};
