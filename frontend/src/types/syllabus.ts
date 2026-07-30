/**
 * Shared option item used by scoped filter dropdowns.
 */
export type FilterOption = {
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
 * Syllabus filter catalogs returned by the backend.
 */
export type SyllabusFilterOptions = {
  headquarters: FilterOption[];
  divisions: FilterOption[];
  faculties: FilterOption[];
  formation_levels: FilterOption[];
  programs: FilterOption[];
  subject_modalities: FilterOption[];
  subjects: FilterOption[];
  groups: FilterOption[];
  teachers: FilterOption[];
  categories: FilterOption[];
};

/**
 * Dashboard query filters supported by the Syllabus backend.
 */
export type SyllabusDashboardFilters = {
  survey_id?: number;
  year?: number;
  period?: number;
  headquarter_id?: number;
  division_id?: number;
  faculty_id?: number;
  formation_level_id?: number;
  program_id?: number;
  semester?: number;
  subject_id?: number;
  subject_modality_id?: number;
  group_id?: number;
  teacher_id?: number;
  category_id?: number;
};

/**
 * Question bank summary returned by the backend.
 */
export type QuestionBankSummary = {
  id: number;
  name: string;
  description: string | null;
  bank_scope: "global" | "program";
  program_id: number | null;
  program_name: string | null;
  creator_id: number;
  creator_name: string;
  created_at: string;
  selected: boolean;
};

/**
 * Survey summary returned by the backend.
 */
export type SurveySummary = {
  id: number;
  program_id: number;
  title: string;
  welcome: string | null;
  year: number;
  period: number;
  start_date: string;
  end_date: string;
  status: string;
  active: boolean;
  program_name: string;
  survey_module: "syllabus" | "sea";
};

/**
 * One student group available to answer a survey.
 */
export type StudentSurveyGroup = {
  id: number;
  name: string;
  subject_name: string;
  semester: number;
  teacher_name: string;
  answered: boolean;
  answered_count: number;
  last_answered_at: string | null;
  attempt_count: number;
  request_id: number | null;
  request_status: "pending" | "approved" | "rejected" | null;
  request_reason: string | null;
  decision_note: string | null;
};

/** One student row in a responsible user's attempt roster. */
export type SurveyAttemptRosterRow = {
  student_id: number;
  student_name: string;
  email: string;
  status: "pending" | "submitted" | "reopen_requested";
  attempt_id: number | null;
  attempt_number: number | null;
  submitted_at: string | null;
  request_id: number | null;
  request_status: "pending" | "approved" | "rejected" | null;
  request_reason: string | null;
  requested_at: string | null;
  decision_note: string | null;
};

/**
 * One selectable answer option in a student-facing survey.
 */
export type StudentSurveyOption = {
  id: number;
  label: string;
  value: string;
};

/**
 * One question in a student-facing survey.
 */
export type StudentSurveyQuestion = {
  id: number;
  description: string;
  question_type: "yes_no" | "true_false" | "single_choice" | "multiple_choice";
  single_answer: boolean;
  options: StudentSurveyOption[];
};

/**
 * One category in a student-facing survey.
 */
export type StudentSurveyCategory = {
  id: number;
  name: string;
  questions: StudentSurveyQuestion[];
};

/**
 * Student survey payload returned by the backend.
 */
export type StudentSurvey = {
  survey: {
    id: number;
    title: string;
    welcome: string | null;
    year: number;
    period: number;
    start_date: string;
    end_date: string;
    program_id: number;
  };
  student: {
    id: number;
    email: string;
    name: string;
  };
  groups: StudentSurveyGroup[];
  categories: StudentSurveyCategory[];
};

/**
 * Student answer submission response.
 */
export type StudentSurveySubmitResult = {
  inserted_answers: number;
};

/**
 * Support response after reopening one student's survey attempt.
 */
export type StudentSurveyReopenResult = {
  reopened_answers: number;
};

/**
 * One answer count row used in the Syllabus dashboard.
 */
export type SyllabusAnswerCount = {
  category_id: number;
  category_name: string;
  question_id: number;
  question: string;
  answer: string;
  total: number;
};

/**
 * One stacked-bar row grouped by question.
 */
export type SyllabusStackedBar = {
  question_id: number;
  question: string;
  category_id: number;
  category_name: string;
  answers: Record<string, number>;
};

/**
 * Weekly tracking row returned by the report endpoint.
 */
export type SyllabusWeeklyTracking = {
  id: number;
  year: number;
  period: number;
  group_id: number;
  group_name: string;
  week_number: number;
  week_end_number?: number | null;
  completed: boolean;
  compliance_percentage: number;
  strategies_used: string | null;
  deliverables: string | null;
  observation: string | null;
  subject_name: string;
  teacher_name: string;
  program_id: number;
  program_name: string;
  formation_level_name: string | null;
};

/**
 * Program-level Syllabus summary used by the institutional dashboard.
 */
export type SyllabusProgramSummary = {
  program_id: number;
  program_name: string;
  formation_level_name: string | null;
  weekly_tracking_count: number;
  qualitative_count: number;
  structural_count: number;
  answers_count: number;
  students_answered: number;
  teachers_count: number;
  active_subjects_count: number;
  average_compliance: number;
};

/**
 * Dashboard payload returned by the Syllabus backend.
 */
export type SyllabusDashboard = {
  filters: SyllabusDashboardFilters;
  report_context?: {
    program_name?: string;
    faculty_name?: string;
    division_name?: string;
    year?: number;
    period?: number;
  };
  kpis: {
    students_answered: number;
    teachers_count: number;
    active_subjects_count: number;
    answers_count: number;
  };
  stacked_bars: SyllabusStackedBar[];
  answer_counts: SyllabusAnswerCount[];
  qualitative_reports: Array<Record<string, unknown>>;
  program_summaries: SyllabusProgramSummary[];
  tracking_report: {
    weekly_tracking: SyllabusWeeklyTracking[];
    subject_qualitative: Array<Record<string, unknown>>;
    structural_observations: Array<Record<string, unknown>>;
    tracking_kpis: Record<string, number>;
  };
};

/**
 * Request payload to create one reusable question bank.
 */
export type QuestionBankCreateRequest = {
  name: string;
  description?: string | null;
  bank_scope: "global" | "program";
  program_id?: number | null;
  creator_id: number;
  categories: Array<{
    name: string;
    display_order?: number | null;
    questions: Array<{
      description: string;
      question_type: "yes_no" | "true_false" | "single_choice" | "multiple_choice";
      single_answer?: boolean | null;
      display_order?: number | null;
      options: Array<{
        label: string;
        value?: string | null;
        display_order?: number | null;
      }>;
    }>;
  }>;
};
