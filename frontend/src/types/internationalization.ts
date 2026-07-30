/**
 * Shared option item used by scoped internationalization filter dropdowns.
 */
export type InternationalizationFilterOption = {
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
 * Internationalization category catalog item returned by the backend.
 */
export type InternationalizationCategory = {
  id: number;
  code: string;
  name: string;
  description: string;
  typical_evidence: string | null;
};

/**
 * Internationalization filter catalogs returned by the backend.
 */
export type InternationalizationFilterOptions = {
  headquarters: InternationalizationFilterOption[];
  divisions: InternationalizationFilterOption[];
  faculties: InternationalizationFilterOption[];
  formation_levels: InternationalizationFilterOption[];
  programs: InternationalizationFilterOption[];
  subjects: InternationalizationFilterOption[];
  groups: InternationalizationFilterOption[];
  teachers: InternationalizationFilterOption[];
  categories: InternationalizationFilterOption[];
};

/**
 * Dashboard query filters supported by the Internationalization backend.
 */
export type InternationalizationDashboardFilters = {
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
  category_id?: number;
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
 * One internationalization record row returned by the dashboard.
 */
export type InternationalizationRecord = {
  id: number;
  year: number;
  period: number;
  category_id: number;
  category_name: string;
  category_names?: string;
  description: string;
  obtained_results: string | null;
  support_resource: string | null;
  high_result: number;
  medium_result: number;
  low_result: number;
  evidence: string | null;
  group_id: number | null;
  group_name: string | null;
  subject_id: number | null;
  subject_name: string | null;
  semester: number | null;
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
 * Category distribution row used by dashboard charts.
 */
export type InternationalizationCategoryDistribution = {
  category_id: number;
  category_name: string;
  total: number;
};

/**
 * Dashboard payload returned by the Internationalization backend.
 */
export type InternationalizationDashboard = {
  filters: InternationalizationDashboardFilters;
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
    programs_count: number;
    evidence_count: number;
  };
  result_distribution: {
    high: number;
    medium: number;
    low: number;
  };
  category_distribution: InternationalizationCategoryDistribution[];
  records: InternationalizationRecord[];
};

/**
 * Request payload used to create one internationalization record.
 */
export type InternationalizationRecordCreateRequest = {
  year: number;
  period: number;
  program_id?: number | null;
  group_id: number;
  teacher_id?: number | null;
  category_id?: number | null;
  category_ids: number[];
  description: string;
  obtained_results?: string | null;
  support_resource?: string | null;
  high_result: number;
  medium_result: number;
  low_result: number;
  evidence?: string | null;
};
