/**
 * Shared option item used by scoped SEA filter dropdowns.
 */
export type SeaFilterOption = {
  id: number;
  name: string;
  program_id?: number;
  program_name?: string;
  entry_profile?: string | null;
  subject_name?: string;
};

/**
 * SEA filter catalogs returned by the backend.
 */
export type SeaFilterOptions = {
  headquarters: SeaFilterOption[];
  divisions: SeaFilterOption[];
  faculties: SeaFilterOption[];
  formation_levels: SeaFilterOption[];
  programs: SeaFilterOption[];
  study_plans: SeaFilterOption[];
  groups: SeaFilterOption[];
  responsibles: SeaFilterOption[];
};

/**
 * Dashboard query filters supported by the SEA backend.
 */
export type SeaDashboardFilters = {
  year?: number;
  period?: number;
  headquarter_id?: number;
  division_id?: number;
  faculty_id?: number;
  formation_level_id?: number;
  program_id?: number;
  responsible_user_id?: number;
  program_level?: "Pregrado" | "Posgrado";
};

/**
 * One SEA dashboard row.
 */
export type SeaDashboardReport = {
  id: number;
  year: number;
  period: number;
  academic_period: string;
  program_level: "Pregrado" | "Posgrado";
  report_date: string;
  study_plan_id: number | null;
  responsible_user_id: number | null;
  curriculum_committee_act_url: string | null;
  sea_test_question_bank_id: number | null;
  sea_test_survey_id: number | null;
  evaluation_observations: string | null;
  meta_conclusions: string | null;
  meta_observations: string | null;
  program_id: number;
  program_name: string;
  study_plan_name: string | null;
  study_plan_entry_profile: string | null;
  faculty_id: number;
  faculty_name: string;
  division_id: number | null;
  division_name: string | null;
  headquarter_id: number;
  headquarter_name: string;
  formation_level_id: number;
  formation_level_name: string;
  responsible_name: string | null;
  moment_entries_count: number;
  improvement_actions_count: number;
  evidence_count: number;
};

/**
 * SEA dashboard payload returned by the backend.
 */
export type SeaDashboard = {
  filters: SeaDashboardFilters;
  kpis: {
    reports_count: number;
    programs_count: number;
    moment_entries_count: number;
    improvement_actions_count: number;
    evidence_count: number;
    sea_question_banks_count: number;
    sea_tests_count: number;
  };
  reports: SeaDashboardReport[];
};

/**
 * One SEA moment entry row.
 */
export type SeaMomentEntry = {
  id?: number;
  moment_type: "entry" | "permanence" | "graduation";
  row_order?: number | null;
  profile?: string | null;
  profile_skill?: string | null;
  instrument?: string | null;
  test_type?: string | null;
  indicator_type?: string | null;
  indicator_formula?: string | null;
  expected_students?: number | null;
  evaluated_students?: number | null;
  indicator_value?: number | null;
  result?: string | null;
  baseline?: string | null;
  achievement_percentage?: number | null;
  achievement_level?: string | null;
  insights?: string | null;
  pedagogical_decision?: string | null;
  curricular_adjustment?: string | null;
  improvement_strategy?: string | null;
  evidence_link?: string | null;
};

/**
 * One SEA improvement action row.
 */
export type SeaImprovementAction = {
  id?: number;
  moment_type: "entry" | "permanence" | "graduation";
  row_order?: number | null;
  impacted_competence?: string | null;
  key_finding?: string | null;
  gap_type?: string | null;
  improvement_action: string;
  intervention_level?: string | null;
  responsible?: string | null;
  tracking_indicator?: string | null;
  baseline?: string | null;
  target?: string | null;
  verification_date?: string | null;
  status?: "completed" | "in_progress" | "pending";
  evidence_link?: string | null;
  global_improvement_indicator?: string | null;
};

/**
 * SEA report upsert payload.
 */
export type SeaReportUpsertRequest = {
  year: number;
  period: number;
  academic_period: string;
  program_id: number;
  study_plan_id?: number | null;
  responsible_user_id?: number | null;
  program_level: "Pregrado" | "Posgrado";
  report_date: string;
  curriculum_committee_act_url?: string | null;
  sea_test_question_bank_id?: number | null;
  sea_test_survey_id?: number | null;
  evaluation_observations?: string | null;
  meta_conclusions?: string | null;
  meta_observations?: string | null;
  created_by_user_id: number;
  moment_entries: SeaMomentEntry[];
  improvement_actions: SeaImprovementAction[];
};

/**
 * Evidence file metadata returned by SEA report details.
 */
export type SeaEvidenceFile = {
  id?: number;
  original_filename: string;
  storage_path?: string;
  content_type?: string | null;
  file_size?: number | null;
  created_at?: string;
};

/**
 * One full SEA report detail response.
 */
export type SeaReportDetail = {
  report: SeaDashboardReport;
  moment_entries: SeaMomentEntry[];
  improvement_actions: SeaImprovementAction[];
  evidence_files: SeaEvidenceFile[];
};
