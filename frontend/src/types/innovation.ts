/**
 * Shared option item used by scoped Innovation filter dropdowns.
 */
export type InnovationFilterOption = {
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
 * Innovation filter catalogs returned by the backend.
 */
export type InnovationFilterOptions = {
  headquarters: InnovationFilterOption[];
  divisions: InnovationFilterOption[];
  faculties: InnovationFilterOption[];
  formation_levels: InnovationFilterOption[];
  programs: InnovationFilterOption[];
  subjects: InnovationFilterOption[];
  groups: InnovationFilterOption[];
  responsibles: InnovationFilterOption[];
};

/**
 * Dashboard query filters supported by the Innovation backend.
 */
export type InnovationDashboardFilters = {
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
  responsible_id?: number;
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
 * One innovation record row returned by the dashboard.
 */
export type InnovationRecord = {
  id: number;
  year: number;
  period: number;
  implemented: boolean;
  strategy: string;
  description: string;
  high_result: number;
  medium_result: number;
  low_result: number;
  evidence: string | null;
  group_id: number | null;
  group_name: string | null;
  subject_id: number | null;
  subject_name: string | null;
  semester: number | null;
  responsible_id: number;
  responsible_name: string;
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
 * Initiative frequency row used by dashboard charts.
 */
export type InnovationInitiativeDistribution = {
  initiative_name: string;
  total: number;
};

/**
 * Dashboard payload returned by the Innovation backend.
 */
export type InnovationDashboard = {
  filters: InnovationDashboardFilters;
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
    people_count: number;
    subjects_count: number;
    programs_count: number;
    evidence_count: number;
  };
  result_distribution: {
    high: number;
    medium: number;
    low: number;
  };
  initiative_distribution: InnovationInitiativeDistribution[];
  records: InnovationRecord[];
};

/**
 * Request payload used to create one innovation record.
 */
export type InnovationRecordCreateRequest = {
  year: number;
  period: number;
  program_id?: number | null;
  group_id: number;
  implemented: boolean;
  strategy?: string | null;
  description?: string | null;
  high_result?: number | null;
  medium_result?: number | null;
  low_result?: number | null;
  evidence?: string | null;
};
