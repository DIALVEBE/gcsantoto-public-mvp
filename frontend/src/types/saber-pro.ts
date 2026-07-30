/**
 * Shared option item used by scoped Saber Pro filter dropdowns.
 */
export type SaberProFilterOption = {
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
  test_type?: string;
};

/**
 * Saber Pro skill or competency catalog item returned by the backend.
 */
export type SaberProSkill = {
  id: number;
  name: string;
  description: string | null;
  test_type: string;
};

/**
 * Saber Pro filter catalogs returned by the backend.
 */
export type SaberProFilterOptions = {
  headquarters: SaberProFilterOption[];
  divisions: SaberProFilterOption[];
  faculties: SaberProFilterOption[];
  formation_levels: SaberProFilterOption[];
  programs: SaberProFilterOption[];
  subjects: SaberProFilterOption[];
  groups: SaberProFilterOption[];
  teachers: SaberProFilterOption[];
  skills: SaberProFilterOption[];
};

/**
 * Dashboard query filters supported by the Saber Pro backend.
 */
export type SaberProDashboardFilters = {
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
  skill_id?: number;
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
 * One Saber Pro record row returned by the dashboard.
 */
export type SaberProRecord = {
  id: number;
  year: number;
  period: number;
  description: string;
  skill_id: number | null;
  skill_name: string | null;
  test_type: string | null;
  implemented: boolean;
  competences: string | null;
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
 * Skill distribution row used by dashboard charts.
 */
export type SaberProSkillDistribution = {
  skill_id: number | null;
  skill_name: string;
  test_type: string;
  total: number;
};

/**
 * Dashboard payload returned by the Saber Pro backend.
 */
export type SaberProDashboard = {
  filters: SaberProDashboardFilters;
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
  skill_distribution: SaberProSkillDistribution[];
  records: SaberProRecord[];
};

/**
 * Request payload used to create one Saber Pro record.
 */
export type SaberProRecordCreateRequest = {
  year: number;
  period: number;
  program_id?: number | null;
  group_id: number;
  teacher_id?: number | null;
  description?: string | null;
  skill_id?: number | null;
  implemented: boolean;
  competences?: string | null;
  support_resource?: string | null;
  high_result?: number | null;
  medium_result?: number | null;
  low_result?: number | null;
  evidence?: string | null;
};
