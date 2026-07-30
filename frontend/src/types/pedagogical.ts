/**
 * Shared option item used by scoped pedagogical filter dropdowns.
 */
export type PedagogicalFilterOption = {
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
 * Pedagogical strategy catalog item returned by the backend.
 */
export type PedagogicalStrategy = {
  id: number;
  code: string;
  name: string;
  description: string;
  theoretical_basis: string | null;
  typical_evidence: string | null;
  requires_custom_detail: boolean;
};

/**
 * Pedagogical filter catalogs returned by the backend.
 */
export type PedagogicalFilterOptions = {
  headquarters: PedagogicalFilterOption[];
  divisions: PedagogicalFilterOption[];
  faculties: PedagogicalFilterOption[];
  formation_levels: PedagogicalFilterOption[];
  programs: PedagogicalFilterOption[];
  subjects: PedagogicalFilterOption[];
  groups: PedagogicalFilterOption[];
  teachers: PedagogicalFilterOption[];
  strategies: PedagogicalFilterOption[];
};

/**
 * Dashboard query filters supported by the Pedagogical backend.
 */
export type PedagogicalDashboardFilters = {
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
  strategy_id?: number;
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
 * One pedagogical record row returned by the dashboard.
 */
export type PedagogicalRecord = {
  id: number;
  year: number;
  period: number;
  strategy_id: number;
  strategy_names?: string;
  strategy_name: string;
  requires_custom_detail: boolean;
  other_strategy_detail: string | null;
  goal: string;
  description: string;
  population: number;
  obtained_results: string | null;
  support_resource: string | null;
  high_result: number;
  medium_result: number;
  low_result: number;
  evidence: string | null;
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
  headquarter_id: number;
  headquarter_name: string;
  evidence_files_count: number;
  evidence_files: EvidenceFileSummary[];
};

/**
 * Strategy distribution row used by dashboard charts.
 */
export type PedagogicalStrategyDistribution = {
  strategy_id: number;
  strategy_name: string;
  total: number;
};

/**
 * Classroom project row returned in pedagogical dashboards.
 */
export type ClassroomProjectRecord = {
  id: number;
  year: number;
  period: number;
  project: string;
  implementation: string;
  high_result: number;
  medium_result: number;
  low_result: number;
  evidence: string | null;
  group_id: number;
  group_name: string;
  subject_id: number;
  subject_name: string;
  semester: number;
  teacher_id: number;
  teacher_name: string;
  program_id: number;
  program_name: string;
  evidence_files_count: number;
  evidence_files: EvidenceFileSummary[];
};

/**
 * Dashboard payload returned by the Pedagogical backend.
 */
export type PedagogicalDashboard = {
  filters: PedagogicalDashboardFilters;
  kpis: {
    records_count: number;
    groups_count: number;
    teachers_count: number;
    subjects_count: number;
    evidence_count: number;
    population_count: number;
  };
  result_distribution: {
    high: number;
    medium: number;
    low: number;
  };
  strategy_distribution: PedagogicalStrategyDistribution[];
  records: PedagogicalRecord[];
  classroom_projects: ClassroomProjectRecord[];
};

/**
 * Request payload used to create one pedagogical strategy record.
 */
export type PedagogicalRecordCreateRequest = {
  year: number;
  period: number;
  group_id: number;
  teacher_id?: number | null;
  strategy_id?: number | null;
  strategy_ids: number[];
  other_strategy_detail?: string | null;
  goal: string;
  description: string;
  population: number;
  obtained_results?: string | null;
  support_resource?: string | null;
  high_result: number;
  medium_result: number;
  low_result: number;
  evidence?: string | null;
};

/**
 * Request payload used to create one classroom project.
 */
export type ClassroomProjectCreateRequest = {
  year: number;
  period: number;
  group_id: number;
  teacher_id?: number | null;
  project: string;
  implementation: string;
  high_result: number;
  medium_result: number;
  low_result: number;
  evidence?: string | null;
};
