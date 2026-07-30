import {
  BarChart3,
  CheckCircle2,
  Download,
  Loader2,
  Plus,
  RefreshCw,
  RotateCcw,
  Save,
  Send,
  Trash2,
  X,
} from "lucide-react";
import { FormEvent, useEffect, useMemo, useState } from "react";

import {
  createQuestionBank,
  deleteQuestionBank,
  downloadSyllabusWordReport,
  getSyllabusDashboard,
  getSyllabusFilters,
  getStudentSurvey,
  listQuestionBanks,
  listStudentSurveys,
  listSurveyAttemptRoster,
  listSurveys,
  publishSurvey,
  saveGroupAnalysis,
  saveStructuralObservation,
  saveSubjectQualitative,
  saveWeeklyTracking,
  selectProgramQuestionBank,
  submitStudentSurveyAnswers,
  requestSurveyReopening,
  decideSurveyReopening,
  unpublishSurvey,
  updateQuestionBank,
  updateSurvey,
} from "./syllabus-api";
import { buildNormalizedRoleSet, getNormalizedUserRoles, roleSetIntersects } from "../../lib/roles";
import type { AuthSession } from "../../types/auth";
import type {
  FilterOption,
  QuestionBankCreateRequest,
  QuestionBankSummary,
  StudentSurvey,
  SurveyAttemptRosterRow,
  SurveySummary,
  SyllabusDashboard,
  SyllabusDashboardFilters,
  SyllabusFilterOptions,
} from "../../types/syllabus";

type SyllabusPageProps = {
  session: AuthSession;
};

type SyllabusTab = "dashboard" | "banks" | "publish" | "attempts" | "tracking" | "reports";

type FilterFormState = {
  survey_id: string;
  year: string;
  period: string;
  program_id: string;
  subject_id: string;
  group_id: string;
  teacher_id: string;
  category_id: string;
};

type QuestionType = "yes_no" | "true_false" | "single_choice" | "multiple_choice";

type QuestionDraft = {
  id: string;
  description: string;
  questionType: QuestionType;
  optionsText: string;
};

type CategoryDraft = {
  id: string;
  name: string;
  questions: QuestionDraft[];
};

const MANAGER_ROLES = buildNormalizedRoleSet([
  "Admin",
  "Docente Currículo",
]);
const QUESTION_BANK_MANAGER_ROLES = buildNormalizedRoleSet(["Director DEA"]);

const CONSULT_ROLES = buildNormalizedRoleSet([
  "Admin",
  "Rector",
  "Vicerrector Académico",
  "Director DEA",
  "Decano División",
  "Decano Facultad",
  "Docente Currículo",
  "Docente",
]);
const STUDENT_ROLES = buildNormalizedRoleSet(["Estudiante"]);

const defaultFilters: FilterFormState = {
  survey_id: "",
  year: "",
  period: "",
  program_id: "",
  subject_id: "",
  group_id: "",
  teacher_id: "",
  category_id: "",
};

const questionTypeOptions: Array<{ value: QuestionType; label: string }> = [
  { value: "yes_no", label: "Sí / No" },
  { value: "true_false", label: "Falso / Verdadero" },
  { value: "single_choice", label: "Selección única" },
  { value: "multiple_choice", label: "Selección múltiple" },
];

const SYLLABUS_QUESTION_CATEGORY_OPTIONS: FilterOption[] = [
  { id: 1, name: "Socialización y claridad del syllabus" },
  { id: 2, name: "Contenidos del syllabus" },
  { id: 3, name: "Pertinencia temática del syllabus" },
  { id: 4, name: "Actividades de aprendizaje previstas en el syllabus" },
  { id: 5, name: "Evaluación definida en el syllabus" },
  { id: 6, name: "Recursos y materiales del syllabus" },
];

/**
 * Renders the functional Syllabus follow-up module.
 *
 * @param props - Current authenticated session.
 */
export function SyllabusPage({ session }: SyllabusPageProps) {
  const [activeTab, setActiveTab] = useState<SyllabusTab>("dashboard");
  const [filters, setFilters] = useState<FilterFormState>(defaultFilters);
  const [filterOptions, setFilterOptions] = useState<SyllabusFilterOptions | null>(null);
  const [dashboard, setDashboard] = useState<SyllabusDashboard | null>(null);
  const [questionBanks, setQuestionBanks] = useState<QuestionBankSummary[]>([]);
  const [surveys, setSurveys] = useState<SurveySummary[]>([]);
  const [selectedProgramId, setSelectedProgramId] = useState("");
  const [includeReportAttachments, setIncludeReportAttachments] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [isWorking, setIsWorking] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const roleNames = useMemo(() => getNormalizedUserRoles(session.user.roles), [session.user.roles]);
  const canConsult = roleSetIntersects(roleNames, CONSULT_ROLES);
  const canManage = roleSetIntersects(roleNames, MANAGER_ROLES);
  const canManageQuestionBanks = roleSetIntersects(roleNames, QUESTION_BANK_MANAGER_ROLES);
  const canAnswerAsStudent = roleSetIntersects(roleNames, STUDENT_ROLES);

  useEffect(() => {
    let isMounted = true;

    /**
     * Loads initial module data without reacting to later filter edits.
     */
    async function loadInitialModuleData(): Promise<void> {
      setIsLoading(true);
      setError(null);
      if (!canConsult && !canManage) {
        setIsLoading(false);
        return;
      }
      try {
        const [nextFilterOptions, nextDashboard] = await Promise.all([
          getSyllabusFilters(),
          canConsult ? getSyllabusDashboard(toDashboardFilters(defaultFilters)) : Promise.resolve(null),
        ]);
        if (!isMounted) {
          return;
        }
        setFilterOptions(nextFilterOptions);
        setDashboard(nextDashboard);
        const firstProgramId = nextFilterOptions.programs[0]?.id ? String(nextFilterOptions.programs[0].id) : "";
        setSelectedProgramId((current) => current || firstProgramId);
        const [nextQuestionBanks, nextSurveys] = await Promise.all([
          listQuestionBanks(firstProgramId ? Number(firstProgramId) : undefined),
          listSurveys(firstProgramId ? Number(firstProgramId) : undefined),
        ]);
        if (!isMounted) {
          return;
        }
        setQuestionBanks(nextQuestionBanks);
        setSurveys(nextSurveys);
      } catch (requestError) {
        if (isMounted) {
          setError(getMessage(requestError));
        }
      } finally {
        if (isMounted) {
          setIsLoading(false);
        }
      }
    }

    void loadInitialModuleData();
    return () => {
      isMounted = false;
    };
  }, [canConsult, canManage]);

  /**
   * Loads filter options, surveys, question banks, and dashboard data.
   */
  async function loadInitialData(): Promise<void> {
    setIsLoading(true);
    setError(null);
    if (!canConsult && !canManage) {
      setIsLoading(false);
      return;
    }
    try {
      const [nextFilterOptions, nextDashboard] = await Promise.all([
        getSyllabusFilters(),
        canConsult ? getSyllabusDashboard(toDashboardFilters(filters)) : Promise.resolve(null),
      ]);
      setFilterOptions(nextFilterOptions);
      setDashboard(nextDashboard);
      const firstProgramId = nextFilterOptions.programs[0]?.id ? String(nextFilterOptions.programs[0].id) : "";
      setSelectedProgramId((current) => current || firstProgramId);
      await refreshLists(firstProgramId ? Number(firstProgramId) : undefined);
    } catch (requestError) {
      setError(getMessage(requestError));
    } finally {
      setIsLoading(false);
    }
  }

  /**
   * Refreshes banks and surveys for the current program selection.
   *
   * @param programId - Optional selected program identifier.
   */
  async function refreshLists(programId?: number): Promise<void> {
    const [nextQuestionBanks, nextSurveys] = await Promise.all([
      listQuestionBanks(programId),
      listSurveys(programId),
    ]);
    setQuestionBanks(nextQuestionBanks);
    setSurveys(nextSurveys);
  }

  /**
   * Applies the dashboard filters selected by the user.
   *
   * @param event - Browser form submit event.
   */
  async function handleApplyFilters(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    await runWork(async () => {
      const nextDashboard = await getSyllabusDashboard(toDashboardFilters(filters));
      setDashboard(nextDashboard);
      setMessage("Filtros aplicados correctamente.");
    });
  }

  /**
   * Clears all dashboard filters and reloads the unrestricted scoped view.
   */
  async function handleResetFilters(): Promise<void> {
    setFilters(defaultFilters);
    await runWork(async () => {
      const nextDashboard = await getSyllabusDashboard(toDashboardFilters(defaultFilters));
      setDashboard(nextDashboard);
      setMessage("Filtros limpiados. Se muestra de nuevo la información disponible para tu rol.");
    });
  }

  /**
   * Downloads the filtered Syllabus Word report.
   */
  async function handleDownloadReport(): Promise<void> {
    await runWork(async () => {
      const file = await downloadSyllabusWordReport(toDashboardFilters(filters), includeReportAttachments);
      const url = window.URL.createObjectURL(file.blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = file.filename ?? (includeReportAttachments ? "informe-seguimiento-syllabus-con-evidencias.zip" : "informe-seguimiento-syllabus.docx");
      link.click();
      window.URL.revokeObjectURL(url);
      setMessage(includeReportAttachments ? "Reporte ZIP con evidencias generado." : "Reporte Word generado.");
    });
  }

  /**
   * Runs a backend action with shared loading and feedback behavior.
   *
   * @param action - Async action to execute.
   */
  async function runWork(action: () => Promise<void>): Promise<void> {
    setIsWorking(true);
    setError(null);
    setMessage(null);
    try {
      await action();
      setMessage("Acción completada correctamente.");
    } catch (requestError) {
      setError(getMessage(requestError));
    } finally {
      setIsWorking(false);
    }
  }

  if (isLoading) {
    return <LoadingPanel />;
  }

  if (!canConsult && !canManage) {
    if (canAnswerAsStudent) {
      return (
        <div className="space-y-5">
          <section>
            <p className="text-sm font-medium text-[var(--text-muted)]">Módulo 1</p>
            <h1 className="mt-1 text-2xl font-semibold tracking-normal">Seguimiento a Syllabus</h1>
            <p className="mt-2 max-w-3xl text-sm leading-6 text-[var(--text-muted)]">
              Responde las encuestas publicadas para los programas y grupos en los que estás matriculado.
            </p>
          </section>
          <StudentAssessmentSection session={session} module="syllabus" />
        </div>
      );
    }
    return (
      <section className="panel">
        <h2 className="panel-title">Seguimiento a Syllabus</h2>
        <p className="mt-2 text-sm text-[var(--text-muted)]">
          Tu rol actual no tiene permisos para consultar este módulo administrativo. El flujo de estudiante para responder
          encuestas se construirá como pantalla separada.
        </p>
      </section>
    );
  }

  return (
    <div className="space-y-5">
      <section className="flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="text-sm font-medium text-[var(--text-muted)]">Módulo 1</p>
          <h1 className="mt-1 text-2xl font-semibold tracking-normal">Seguimiento a Syllabus</h1>
          <p className="mt-2 max-w-3xl text-sm leading-6 text-[var(--text-muted)]">
            Gestiona el seguimiento curricular del syllabus, sus contenidos, pertinencia temática, bitácora semestral
            y reportes filtrados por el alcance de tu rol.
          </p>
        </div>
        <button className="secondary-button px-4" disabled={isWorking} type="button" onClick={() => void loadInitialData()}>
          <RefreshCw aria-hidden="true" className="h-4 w-4" />
          Actualizar
        </button>
      </section>

      <Feedback error={error} message={message} onDismiss={() => {
        setError(null);
        setMessage(null);
      }} />

      <div className="flex flex-wrap gap-2">
        <TabButton active={activeTab === "dashboard"} label="Dashboard" onClick={() => setActiveTab("dashboard")} />
        {canManageQuestionBanks ? <TabButton active={activeTab === "banks"} label="Bancos" onClick={() => setActiveTab("banks")} /> : null}
        {canManage ? <TabButton active={activeTab === "publish"} label="Publicar" onClick={() => setActiveTab("publish")} /> : null}
        {canManage ? <TabButton active={activeTab === "attempts"} label="Intentos" onClick={() => setActiveTab("attempts")} /> : null}
        {canManage ? <TabButton active={activeTab === "tracking"} label="Bitácora" onClick={() => setActiveTab("tracking")} /> : null}
        <TabButton active={activeTab === "reports"} label="Reporte" onClick={() => setActiveTab("reports")} />
      </div>

      {activeTab === "dashboard" && filterOptions ? (
        <DashboardSection
          dashboard={dashboard}
          filters={filters}
          options={filterOptions}
          isWorking={isWorking}
          setFilters={setFilters}
          onApplyFilters={handleApplyFilters}
          onResetFilters={handleResetFilters}
        />
      ) : null}

      {activeTab === "banks" && canManageQuestionBanks && filterOptions ? (
        <BanksSection
          isWorking={isWorking}
          options={filterOptions}
          questionBanks={questionBanks}
          selectedProgramId={selectedProgramId}
          session={session}
          onProgramChange={(programId) => {
            setSelectedProgramId(programId);
            void refreshLists(toOptionalNumber(programId));
          }}
          onRefresh={() => refreshLists(toOptionalNumber(selectedProgramId))}
          onRun={runWork}
        />
      ) : null}

      {activeTab === "publish" && canManage && filterOptions ? (
        <PublishSection
          isWorking={isWorking}
          options={filterOptions}
          questionBanks={questionBanks}
          selectedProgramId={selectedProgramId}
          session={session}
          surveys={surveys}
          onRefresh={() => refreshLists(toOptionalNumber(selectedProgramId))}
          onRun={runWork}
        />
      ) : null}

      {activeTab === "tracking" && canManage && filterOptions ? (
        <TrackingSection
          isWorking={isWorking}
          options={filterOptions}
          session={session}
          surveys={surveys}
          onRun={runWork}
        />
      ) : null}

      {activeTab === "attempts" && canManage && filterOptions ? (
        <AttemptManagementSection module="syllabus" groups={filterOptions.groups} surveys={surveys} />
      ) : null}

      {activeTab === "reports" && filterOptions ? (
        <ReportsSection
          dashboard={dashboard}
          filters={filters}
          includeAttachments={includeReportAttachments}
          isWorking={isWorking}
          options={filterOptions}
          setFilters={setFilters}
          setIncludeAttachments={setIncludeReportAttachments}
          onDownloadReport={handleDownloadReport}
          onApplyFilters={handleApplyFilters}
          onResetFilters={handleResetFilters}
        />
      ) : null}
    </div>
  );
}

/**
 * Renders the student-facing survey response workflow.
 */
export function StudentAssessmentSection({
  session,
  module,
}: {
  session: AuthSession;
  module: "syllabus" | "sea";
}) {
  const [surveys, setSurveys] = useState<SurveySummary[]>([]);
  const [selectedSurveyId, setSelectedSurveyId] = useState("");
  const [survey, setSurvey] = useState<StudentSurvey | null>(null);
  const [selectedGroupId, setSelectedGroupId] = useState("");
  const [answers, setAnswers] = useState<Record<number, string[]>>({});
  const [isLoading, setIsLoading] = useState(true);
  const [isWorking, setIsWorking] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [submissionKey, setSubmissionKey] = useState<string>(() => crypto.randomUUID());
  const [reopenReason, setReopenReason] = useState("");
  const [showReopenForm, setShowReopenForm] = useState(false);
  const selectedGroup = survey?.groups.find((group) => String(group.id) === selectedGroupId) ?? null;

  useEffect(() => {
    if (!survey || !selectedGroupId || selectedGroup?.answered) return;
    const key = studentDraftKey(module, session.user.id, survey.survey.id, Number(selectedGroupId));
    window.localStorage.setItem(key, JSON.stringify({ answers, submissionKey }));
  }, [answers, module, selectedGroup?.answered, selectedGroupId, session.user.id, submissionKey, survey]);

  useEffect(() => {
    let isMounted = true;

    /**
     * Loads surveys available to the current student.
     */
    async function loadAvailableSurveys(): Promise<void> {
      setIsLoading(true);
      setError(null);
      try {
        const nextSurveys = await listStudentSurveys(module);
        if (!isMounted) {
          return;
        }
        setSurveys(nextSurveys);
        const firstSurvey = nextSurveys[0];
        if (firstSurvey) {
          setSelectedSurveyId(String(firstSurvey.id));
          await loadSurvey(firstSurvey.id);
        }
      } catch (requestError) {
        if (isMounted) {
          setError(getMessage(requestError));
        }
      } finally {
        if (isMounted) {
          setIsLoading(false);
        }
      }
    }

    /**
     * Loads one survey by id and prepares empty answer state.
     */
    async function loadSurvey(surveyId: number): Promise<void> {
      const nextSurvey = await getStudentSurvey(surveyId, session.user.email, module);
      if (!isMounted) {
        return;
      }
      setSurvey(nextSurvey);
      const firstGroupId = nextSurvey.groups[0]?.id;
      setSelectedGroupId(firstGroupId ? String(firstGroupId) : "");
      restoreStudentDraft(nextSurvey.survey.id, firstGroupId);
    }

    void loadAvailableSurveys();
    return () => {
      isMounted = false;
    };
    // Loading is intentionally restarted only when the authenticated student or module changes.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [module, session.user.email, session.user.id]);

  /**
   * Loads a selected student survey.
   */
  async function handleSurveyChange(value: string): Promise<void> {
    setSelectedSurveyId(value);
    setSurvey(null);
    setAnswers({});
    setShowReopenForm(false);
    setReopenReason("");
    if (!value) {
      return;
    }
    await runStudentWork(async () => {
      const nextSurvey = await getStudentSurvey(requiredNumber(value, "Selecciona una encuesta."), session.user.email, module);
      setSurvey(nextSurvey);
      const firstGroupId = nextSurvey.groups[0]?.id;
      setSelectedGroupId(firstGroupId ? String(firstGroupId) : "");
      restoreStudentDraft(nextSurvey.survey.id, firstGroupId);
    });
  }

  /** Restores unconfirmed answers and the idempotency key after a reload. */
  function restoreStudentDraft(surveyId: number, groupId?: number): void {
    if (!groupId) {
      setAnswers({});
      setSubmissionKey(crypto.randomUUID());
      return;
    }
    const rawDraft = window.localStorage.getItem(studentDraftKey(module, session.user.id, surveyId, groupId));
    if (!rawDraft) {
      setAnswers({});
      setSubmissionKey(crypto.randomUUID());
      return;
    }
    try {
      const draft = JSON.parse(rawDraft) as { answers?: Record<number, string[]>; submissionKey?: string };
      setAnswers(draft.answers ?? {});
      setSubmissionKey(draft.submissionKey ?? crypto.randomUUID());
    } catch {
      setAnswers({});
      setSubmissionKey(crypto.randomUUID());
    }
  }

  /**
   * Stores one answer selection in component state.
   */
  function updateAnswer(questionId: number, value: string, checked: boolean, singleAnswer: boolean): void {
    setAnswers((current) => {
      if (singleAnswer) {
        return { ...current, [questionId]: [value] };
      }
      const previousValues = current[questionId] ?? [];
      const nextValues = checked
        ? [...new Set([...previousValues, value])]
        : previousValues.filter((item) => item !== value);
      return { ...current, [questionId]: nextValues };
    });
  }

  /**
   * Submits student answers for the selected group.
   */
  async function handleSubmit(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    if (!survey) {
      return;
    }
    await runStudentWork(async () => {
      if (selectedGroup?.answered) {
        throw new Error("Esta encuesta ya fue diligenciada. Solo se permite un intento.");
      }
      const payloadAnswers = survey.categories.flatMap((category) =>
        category.questions.map((question) => ({
          question_id: question.id,
          values: answers[question.id] ?? [],
        })),
      );
      const unanswered = payloadAnswers.find((answer) => answer.values.length === 0);
      if (unanswered) {
        throw new Error("Responde todas las preguntas antes de enviar la encuesta.");
      }
      const result = await submitStudentSurveyAnswers(survey.survey.id, {
        student_email: session.user.email,
        group_id: requiredNumber(selectedGroupId, "Selecciona el grupo que vas a evaluar."),
        answers: payloadAnswers,
        submission_key: submissionKey,
      }, module);
      window.localStorage.removeItem(
        studentDraftKey(module, session.user.id, survey.survey.id, Number(selectedGroupId)),
      );
      const refreshedSurvey = await getStudentSurvey(survey.survey.id, session.user.email, module);
      setSurvey(refreshedSurvey);
      setSubmissionKey(crypto.randomUUID());
      setShowReopenForm(false);
      setMessage(`Encuesta enviada correctamente. Respuestas registradas: ${result.inserted_answers}.`);
    });
  }

  /** Sends a support request without reopening the attempt directly. */
  async function handleReopenRequest(): Promise<void> {
    if (!survey || !selectedGroup || reopenReason.trim().length < 10) {
      setError("Describe el inconveniente con al menos 10 caracteres.");
      return;
    }
    await runStudentWork(async () => {
      await requestSurveyReopening(survey.survey.id, selectedGroup.id, reopenReason.trim(), module);
      const refreshedSurvey = await getStudentSurvey(survey.survey.id, session.user.email, module);
      setSurvey(refreshedSurvey);
      setReopenReason("");
      setShowReopenForm(false);
      setMessage("Solicitud enviada. El responsable revisará si corresponde reabrir el intento.");
    });
  }

  /**
   * Runs a student action with shared feedback behavior.
   */
  async function runStudentWork(action: () => Promise<void>): Promise<void> {
    setIsWorking(true);
    setError(null);
    setMessage(null);
    try {
      await action();
    } catch (requestError) {
      setError(getMessage(requestError));
    } finally {
      setIsWorking(false);
    }
  }

  if (isLoading) {
    return <LoadingPanel />;
  }

  return (
    <section className="panel">
      <div className="flex flex-col gap-3 md:flex-row md:items-start md:justify-between">
        <div>
          <h2 className="panel-title">{module === "sea" ? "Pruebas SEA disponibles" : "Seguimientos de Syllabus disponibles"}</h2>
          <p className="mt-2 text-sm text-[var(--text-muted)]">
            {module === "sea"
              ? "Solo aparecen pruebas publicadas para programas en los que tienes grupos matriculados."
              : "Esta evaluación revisa el syllabus del espacio académico: contenidos, pertinencia, actividades, evaluación y recursos. No evalúa al docente."}
          </p>
        </div>
        <span className="status-pill">{session.user.email}</span>
      </div>

      <div className="mt-4">
        <Feedback error={error} message={message} onDismiss={() => {
          setError(null);
          setMessage(null);
        }} />
      </div>

      {surveys.length ? (
        <form className="mt-5 grid gap-5" onSubmit={handleSubmit}>
          <FormSelect
            label={module === "sea" ? "Prueba" : "Seguimiento de Syllabus"}
            options={[
              { value: "", label: "Selecciona una encuesta publicada" },
              ...surveys.map((item) => ({
                value: String(item.id),
                label: `${item.title} · ${item.program_name} · ${item.year}-${item.period}`,
              })),
            ]}
            value={selectedSurveyId}
            onChange={(value) => void handleSurveyChange(value)}
          />

          {survey ? (
            <>
              <OptionSelect
                label="Grupo"
                options={survey.groups.map((group) => ({
                  id: group.id,
                  name: `${group.subject_name} · Grupo ${group.name}`,
                }))}
                placeholder={module === "sea" ? "Selecciona el grupo que vas a evaluar" : "Selecciona el grupo del syllabus que vas a revisar"}
                value={selectedGroupId}
                onChange={(value) => {
                  setSelectedGroupId(value);
                  setShowReopenForm(false);
                  setReopenReason("");
                  restoreStudentDraft(survey.survey.id, Number(value));
                }}
              />

              {selectedGroup?.answered ? (
                <div className="space-y-3 rounded-md border border-emerald-300 bg-emerald-50 px-4 py-3 text-sm text-emerald-900 dark:border-emerald-900/60 dark:bg-emerald-950/40 dark:text-emerald-100">
                  <div className="flex items-start gap-3">
                    <CheckCircle2 aria-hidden="true" className="mt-0.5 h-5 w-5 shrink-0" />
                    <div>
                      <p className="font-semibold">Encuesta diligenciada correctamente.</p>
                      <p className="mt-1">
                        Ya terminaste esta encuesta para el grupo seleccionado
                        {selectedGroup.last_answered_at ? ` el ${formatDateTime(selectedGroup.last_answered_at)}` : ""}.
                        El sistema permite un solo intento.
                      </p>
                    </div>
                  </div>
                  {selectedGroup.request_status === "pending" ? (
                    <p className="rounded-md border border-amber-300 bg-amber-50 px-3 py-2 font-semibold text-amber-900 dark:border-amber-900/60 dark:bg-amber-950/40 dark:text-amber-100">
                      Tu solicitud de reapertura está pendiente de revisión.
                    </p>
                  ) : (
                    <>
                      {!showReopenForm ? (
                        <button className="secondary-button justify-self-start px-4" disabled={isWorking} type="button" onClick={() => setShowReopenForm(true)}>
                          <RotateCcw className="h-4 w-4" />
                          Solicitar reapertura
                        </button>
                      ) : (
                        <div className="grid gap-2 rounded-md border border-[var(--border-soft)] bg-[var(--surface)] p-3">
                          <p className="text-sm font-semibold text-[var(--text)]">Solicitud de reapertura</p>
                          <textarea className="form-input min-h-24 resize-y" maxLength={2000} placeholder="Explica el problema de conexión o soporte que ocurrió. *" value={reopenReason} onChange={(event) => setReopenReason(event.target.value)} />
                          <div className="flex flex-wrap gap-2">
                            <button className="secondary-button px-4" disabled={isWorking} type="button" onClick={() => { setShowReopenForm(false); setReopenReason(""); }}>
                              Cancelar
                            </button>
                            <button className="primary-button px-4" disabled={isWorking || reopenReason.trim().length < 10} type="button" onClick={() => void handleReopenRequest()}>
                              Enviar solicitud
                            </button>
                          </div>
                        </div>
                      )}
                    </>
                  )}
                </div>
              ) : null}

              {!selectedGroup?.answered ? (
                <>
                  <div className="rounded-md border border-[var(--border-soft)] bg-[var(--surface-muted)] px-4 py-3 text-sm text-[var(--text-muted)]">
                    Solo tienes un intento para responder este seguimiento. Evalúa el syllabus del espacio académico, no al docente.
                    El intento se registra únicamente cuando el servidor confirma el envío.
                  </div>

                  <div className="space-y-4">
                    {survey.categories.map((category) => (
                      <div className="rounded-md border border-[var(--border-soft)] bg-[var(--surface-muted)] p-4" key={category.id}>
                        <h3 className="text-sm font-bold">{category.name}</h3>
                        <div className="mt-4 space-y-4">
                          {category.questions.map((question) => (
                            <fieldset className="rounded-md border border-[var(--border-soft)] bg-[var(--surface)] p-4" key={question.id}>
                              <legend className="px-1 text-sm font-semibold">{question.description}</legend>
                              <div className="mt-3 grid gap-2 sm:grid-cols-2">
                                {question.options.map((option) => {
                                  const inputType = question.single_answer ? "radio" : "checkbox";
                                  const checked = (answers[question.id] ?? []).includes(option.value);
                                  return (
                                    <label className="option-choice" key={option.id}>
                                      <input
                                        checked={checked}
                                        name={`question-${question.id}`}
                                        type={inputType}
                                        value={option.value}
                                        onChange={(event) =>
                                          updateAnswer(question.id, option.value, event.target.checked, question.single_answer)
                                        }
                                      />
                                      <span>{option.label}</span>
                                    </label>
                                  );
                                })}
                              </div>
                            </fieldset>
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>

                  <button className="primary-button w-full md:w-fit md:px-5" disabled={isWorking} type="submit">
                    {isWorking ? <Loader2 aria-hidden="true" className="h-5 w-5 animate-spin" /> : <Send aria-hidden="true" className="h-5 w-5" />}
                    Enviar respuestas
                  </button>
                </>
              ) : null}
            </>
          ) : null}
        </form>
      ) : (
        <EmptyState text="No tienes encuestas publicadas disponibles por ahora." />
      )}
    </section>
  );
}

/** Renders the responsible-user roster and reopening decisions. */
export function AttemptManagementSection({
  module,
  groups,
  surveys,
}: {
  module: "syllabus" | "sea";
  groups: FilterOption[];
  surveys: SurveySummary[];
}) {
  const [surveyId, setSurveyId] = useState("");
  const [groupId, setGroupId] = useState("");
  const [rows, setRows] = useState<SurveyAttemptRosterRow[]>([]);
  const [isWorking, setIsWorking] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [decisionDraft, setDecisionDraft] = useState<{
    row: SurveyAttemptRosterRow;
    decision: "approved" | "rejected";
    note: string;
  } | null>(null);
  const selectedSurvey = surveys.find((survey) => String(survey.id) === surveyId);
  const availableGroups = selectedSurvey
    ? groups.filter((group) => group.program_id === selectedSurvey.program_id)
    : [];

  /** Loads attempt state after a survey and group are selected. */
  async function loadRoster(): Promise<void> {
    if (!surveyId || !groupId) return;
    setIsWorking(true);
    setError(null);
    try {
      setRows(await listSurveyAttemptRoster(Number(surveyId), Number(groupId), module));
    } catch (requestError) {
      setError(getMessage(requestError));
    } finally {
      setIsWorking(false);
    }
  }

  /** Records an approval or rejection and refreshes the roster. */
  async function submitDecision(): Promise<void> {
    if (!decisionDraft?.row.request_id) return;
    if (decisionDraft.decision === "rejected" && decisionDraft.note.trim().length < 5) {
      setError("Indica brevemente el motivo del rechazo.");
      return;
    }
    setIsWorking(true);
    setError(null);
    try {
      await decideSurveyReopening(
        decisionDraft.row.request_id,
        decisionDraft.decision,
        decisionDraft.note.trim() || null,
        module,
      );
      setMessage(decisionDraft.decision === "approved" ? "Intento reabierto correctamente." : "Solicitud rechazada.");
      setDecisionDraft(null);
      await loadRoster();
    } catch (requestError) {
      setError(getMessage(requestError));
    } finally {
      setIsWorking(false);
    }
  }

  return (
    <section className="panel space-y-4">
      <div>
        <h2 className="panel-title">Estado de estudiantes e intentos</h2>
        <p className="mt-2 text-sm text-[var(--text-muted)]">
          Consulta quién respondió y decide solicitudes de reapertura dentro de tu alcance.
        </p>
      </div>
      <Feedback error={error} message={message} onDismiss={() => { setError(null); setMessage(null); }} />
      <div className="grid gap-3 md:grid-cols-[1fr_1fr_auto]">
        <FormSelect label="Encuesta o prueba *" options={[{ value: "", label: "Selecciona" }, ...surveys.map((survey) => ({ value: String(survey.id), label: `${survey.title} · ${survey.year}-${survey.period}` }))]} value={surveyId} onChange={(value) => { setSurveyId(value); setGroupId(""); setRows([]); }} />
        <OptionSelect label="Grupo *" options={availableGroups} placeholder="Selecciona un grupo" value={groupId} onChange={(value) => { setGroupId(value); setRows([]); }} />
        <button className="secondary-button self-end px-4" disabled={isWorking || !surveyId || !groupId} type="button" onClick={() => void loadRoster()}><RefreshCw className="h-4 w-4" />Consultar</button>
      </div>
      {decisionDraft ? (
        <div className="rounded-md border border-[var(--brand-info)] bg-[var(--surface-muted)] p-4">
          <div className="flex flex-col gap-2 md:flex-row md:items-start md:justify-between">
            <div>
              <h3 className="text-sm font-semibold">
                {decisionDraft.decision === "approved" ? "Aprobar reapertura" : "Rechazar solicitud"}
              </h3>
              <p className="mt-1 text-sm text-[var(--text-muted)]">
                {decisionDraft.row.student_name} · {decisionDraft.row.email}
              </p>
            </div>
            <button className="secondary-button min-h-9 px-3 text-xs" disabled={isWorking} type="button" onClick={() => setDecisionDraft(null)}>
              Cancelar
            </button>
          </div>
          <p className="mt-3 text-sm text-[var(--text-muted)]">
            Solicitud del estudiante: {decisionDraft.row.request_reason || "Sin detalle registrado."}
          </p>
          <textarea
            className="form-input mt-3 min-h-28 resize-y"
            maxLength={2000}
            placeholder={decisionDraft.decision === "approved"
              ? "Observación opcional para auditoría. Ejemplo: Se aprueba por falla de conectividad reportada."
              : "Motivo del rechazo. Ejemplo: No se evidencia falla técnica o la solicitud no aplica."}
            value={decisionDraft.note}
            onChange={(event) => setDecisionDraft({ ...decisionDraft, note: event.target.value })}
          />
          <div className="mt-3 flex flex-wrap gap-2">
            <button
              className="primary-button px-4"
              disabled={isWorking || (decisionDraft.decision === "rejected" && decisionDraft.note.trim().length < 5)}
              type="button"
              onClick={() => void submitDecision()}
            >
              {decisionDraft.decision === "approved" ? "Confirmar reapertura" : "Confirmar rechazo"}
            </button>
          </div>
        </div>
      ) : null}
      {rows.length ? (
        <div className="overflow-x-auto rounded-md border border-[var(--border-soft)]">
          <table className="min-w-full text-sm">
            <thead className="bg-[var(--brand-primary)] text-left text-white"><tr><th className="px-4 py-3">Estudiante</th><th className="px-4 py-3">Estado</th><th className="px-4 py-3">Envío</th><th className="px-4 py-3">Solicitud</th><th className="px-4 py-3">Acción</th></tr></thead>
            <tbody className="divide-y divide-[var(--border-soft)]">{rows.map((row) => (
              <tr key={row.student_id}><td className="px-4 py-3"><p className="font-semibold">{row.student_name}</p><p className="text-xs text-[var(--text-muted)]">{row.email}</p></td><td className="px-4 py-3">{attemptStatusLabel(row.status)}</td><td className="px-4 py-3">{row.submitted_at ? formatDateTime(row.submitted_at) : "—"}</td><td className="max-w-xs px-4 py-3">{row.request_reason ?? "—"}</td><td className="px-4 py-3">{row.request_status === "pending" ? <div className="flex gap-2"><button className="primary-button min-h-10 px-3" disabled={isWorking} type="button" onClick={() => setDecisionDraft({ row, decision: "approved", note: "" })}>Aprobar</button><button className="secondary-button min-h-10 px-3" disabled={isWorking} type="button" onClick={() => setDecisionDraft({ row, decision: "rejected", note: "" })}>Rechazar</button></div> : "—"}</td></tr>
            ))}</tbody>
          </table>
        </div>
      ) : surveyId && groupId && !isWorking ? <EmptyState text="Consulta el grupo para ver estudiantes pendientes y respondidos." /> : null}
    </section>
  );
}

/** Converts backend attempt states into concise Spanish labels. */
function attemptStatusLabel(status: SurveyAttemptRosterRow["status"]): string {
  if (status === "submitted") return "Respondido";
  if (status === "reopen_requested") return "Reapertura solicitada";
  return "Pendiente";
}

/** Converts survey publication states into concise Spanish labels. */
function surveyStatusLabel(status: string): string {
  if (status === "published") return "Publicada";
  if (status === "closed") return "Cerrada";
  if (status === "draft") return "Borrador";
  return status;
}

/** Builds an account, module, survey, and group-specific local draft key. */
function studentDraftKey(
  module: "syllabus" | "sea",
  studentId: number,
  surveyId: number,
  groupId: number,
): string {
  return `gcsantoto:${studentId}:${module}:survey:${surveyId}:group:${groupId}:draft`;
}

/**
 * Displays dashboard filters, KPIs, chart-like answer counts, and recent tracking rows.
 */
function DashboardSection({
  dashboard,
  filters,
  options,
  isWorking,
  setFilters,
  onApplyFilters,
  onResetFilters,
}: {
  dashboard: SyllabusDashboard | null;
  filters: FilterFormState;
  options: SyllabusFilterOptions;
  isWorking: boolean;
  setFilters: (filters: FilterFormState) => void;
  onApplyFilters: (event: FormEvent<HTMLFormElement>) => void;
  onResetFilters: () => Promise<void>;
}) {
  const maxAnswerCount = Math.max(...(dashboard?.answer_counts.map((row) => Number(row.total)) ?? [1]), 1);

  return (
    <div className="grid gap-4 xl:grid-cols-[320px_1fr]">
      <FilterPanel
        filters={filters}
        options={options}
        isWorking={isWorking}
        setFilters={setFilters}
        onReset={onResetFilters}
        onSubmit={onApplyFilters}
      />

      <div className="space-y-4">
        <section className="grid gap-4 md:grid-cols-4">
          <MetricCard label="Estudiantes que contestaron" value={dashboard?.kpis.students_answered ?? 0} />
          <MetricCard label="Responsables académicos" value={dashboard?.kpis.teachers_count ?? 0} />
          <MetricCard label="Espacios activos" value={dashboard?.kpis.active_subjects_count ?? 0} />
          <MetricCard label="Respuestas registradas" value={dashboard?.kpis.answers_count ?? 0} />
        </section>

        <section className="panel">
          <h2 className="panel-title">Programas encontrados</h2>
          <p className="mt-1 text-sm text-[var(--text-muted)]">
            Esta vista consolida respuestas, bitácora, análisis cualitativo y observaciones estructurales dentro de tu alcance.
          </p>
          <DataTable
            emptyText="No hay programas con información de Syllabus para los filtros actuales."
            headers={["Programa", "Nivel", "Respuestas", "Bitácora semestral", "Análisis", "Observaciones", "Cumplimiento"]}
            rows={(dashboard?.program_summaries ?? []).map((row) => [
              row.program_name,
              row.formation_level_name || "Sin nivel",
              String(row.answers_count),
              String(row.weekly_tracking_count),
              String(row.qualitative_count),
              String(row.structural_count),
              `${row.average_compliance}%`,
            ])}
          />
        </section>

        <section className="panel">
          <div className="flex items-center justify-between">
            <h2 className="panel-title">Frecuencia de respuestas</h2>
            <BarChart3 aria-hidden="true" className="h-4 w-4 text-[var(--brand-accent)]" />
          </div>
          <div className="mt-4 space-y-3">
            {dashboard?.answer_counts.length ? (
              dashboard.answer_counts.slice(0, 12).map((row) => (
                <div key={`${row.question_id}-${row.answer}`} className="space-y-1">
                  <div className="flex gap-3 text-sm">
                    <span className="min-w-20 font-semibold">{row.answer}</span>
                    <span className="line-clamp-1 text-[var(--text-muted)]">{row.question}</span>
                    <span className="ml-auto font-semibold">{row.total}</span>
                  </div>
                  <div className="h-2 rounded-full bg-[var(--surface-muted)]">
                    <div
                      className="h-2 rounded-full bg-[var(--brand-info)]"
                      style={{ width: `${Math.max((Number(row.total) / maxAnswerCount) * 100, 4)}%` }}
                    />
                  </div>
                </div>
              ))
            ) : (
              <EmptyState text="Aún no hay respuestas para los filtros seleccionados." />
            )}
          </div>
        </section>

        <section className="panel">
          <h2 className="panel-title">Bitácora semestral reciente</h2>
          <DataTable
            emptyText="No hay bitácoras semestrales para los filtros actuales."
            headers={["Espacio", "Grupo", "Periodo", "Cumplimiento", "Observación"]}
            rows={(dashboard?.tracking_report.weekly_tracking ?? []).slice(0, 8).map((row) => [
              row.subject_name,
              row.group_name,
              `${row.year}-${row.period}`,
              `${row.compliance_percentage}%`,
              row.observation || "Sin observación",
            ])}
          />
        </section>
      </div>
    </div>
  );
}

/**
 * Renders question bank creation and selection workflows.
 */
function BanksSection({
  isWorking,
  options,
  questionBanks,
  selectedProgramId,
  session,
  onProgramChange,
  onRefresh,
  onRun,
}: {
  isWorking: boolean;
  options: SyllabusFilterOptions;
  questionBanks: QuestionBankSummary[];
  selectedProgramId: string;
  session: AuthSession;
  onProgramChange: (programId: string) => void;
  onRefresh: () => Promise<void>;
  onRun: (action: () => Promise<void>) => Promise<void>;
}) {
  const [bankName, setBankName] = useState("");
  const [bankDescription, setBankDescription] = useState("");
  const [programId, setProgramId] = useState(selectedProgramId);
  const [categories, setCategories] = useState<CategoryDraft[]>(() => createDefaultQuestionCategories());
  const [selectedBankId, setSelectedBankId] = useState("");
  const [editingBankId, setEditingBankId] = useState<number | null>(null);

  useEffect(() => {
    setProgramId(selectedProgramId);
  }, [selectedProgramId]);

  /**
   * Creates a bank from the dynamic categories and questions entered by the user.
   *
   * @param event - Browser form submit event.
   */
  async function handleCreateBank(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    await onRun(async () => {
      if (editingBankId) {
        await updateQuestionBank(editingBankId, {
          name: bankName,
          description: bankDescription || null,
        });
        clearBankForm();
        await onRefresh();
        return;
      }
      const payload: QuestionBankCreateRequest = {
        name: bankName,
        description: bankDescription || null,
        bank_scope: "global",
        program_id: null,
        creator_id: session.user.id,
        categories: buildQuestionBankCategories(categories),
      };
      await createQuestionBank(payload);
      setBankName("");
      setBankDescription("");
      setCategories(createDefaultQuestionCategories());
      await onRefresh();
    });
  }

  /** Loads one bank into metadata edit mode. */
  function startEditingBank(bank: QuestionBankSummary): void {
    setEditingBankId(bank.id);
    setBankName(bank.name);
    setBankDescription(bank.description ?? "");
    setProgramId(bank.program_id ? String(bank.program_id) : selectedProgramId);
  }

  /** Resets the bank form to creation mode. */
  function clearBankForm(): void {
    setEditingBankId(null);
    setBankName("");
    setBankDescription("");
    setProgramId(selectedProgramId);
    setCategories(createDefaultQuestionCategories());
  }

  /** Deactivates one bank after explicit confirmation. */
  async function handleDeleteBank(bank: QuestionBankSummary): Promise<void> {
    const confirmed = window.confirm(`¿Eliminar "${bank.name}"? Ya no se podrá seleccionar, pero las encuestas históricas se conservan.`);
    if (!confirmed) {
      return;
    }
    await onRun(async () => {
      await deleteQuestionBank(bank.id);
      if (editingBankId === bank.id) {
        clearBankForm();
      }
      if (selectedBankId === String(bank.id)) {
        setSelectedBankId("");
      }
      await onRefresh();
    });
  }

  /**
   * Selects one question bank as active for the chosen program.
   *
   * @param event - Browser form submit event.
   */
  async function handleSelectBank(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    await onRun(async () => {
      await selectProgramQuestionBank({
        program_id: requiredNumber(programId, "Selecciona un programa."),
        question_bank_id: requiredNumber(selectedBankId, "Selecciona un banco de preguntas."),
        selected_by_user_id: session.user.id,
      });
      await onRefresh();
    });
  }

  return (
    <div className="grid gap-4 xl:grid-cols-[1fr_380px]">
      <section className="panel">
        <h2 className="panel-title">{editingBankId ? "Editar banco global de Syllabus" : "Crear banco global de Syllabus"}</h2>
        <p className="mt-2 text-sm text-[var(--text-muted)]">
          {editingBankId
            ? "Edita nombre y descripción. Las preguntas no se modifican aquí para proteger encuestas ya publicadas."
            : "Solo Dirección de Enseñanza y Aprendizaje crea este banco estándar. Las preguntas deben evaluar el syllabus, sus contenidos y su pertinencia, no el desempeño del docente."}
        </p>
        <form className="mt-5 grid gap-4" onSubmit={handleCreateBank}>
          <FormInput
            label="Nombre del banco"
            placeholder="Ejemplo: Banco institucional de seguimiento a Syllabus 2026-1"
            value={bankName}
            onChange={setBankName}
          />
          <FormTextarea
            label="Descripción"
            placeholder="Describe el propósito del banco, a quién aplica y cómo debe interpretarse la encuesta."
            required={false}
            value={bankDescription}
            onChange={setBankDescription}
          />
          <div className="rounded-md border border-[var(--border-soft)] bg-[var(--surface-muted)] p-4 text-sm text-[var(--text-muted)]">
            Alcance: banco global institucional para todos los programas. No se crean bancos por facultad, programa o docente.
          </div>
          {editingBankId ? (
            <div className="rounded-md border border-[var(--border-soft)] bg-[var(--surface-muted)] p-4 text-sm text-[var(--text-muted)]">
              Para cambiar preguntas, crea un nuevo banco o clona el existente cuando implementemos versionado de bancos.
            </div>
          ) : (
            <QuestionBankBuilder
              categories={categories}
              categoryOptions={SYLLABUS_QUESTION_CATEGORY_OPTIONS}
              setCategories={setCategories}
            />
          )}
          <div className="flex flex-wrap gap-2">
            <button className="primary-button w-full md:w-fit md:px-5" disabled={isWorking} type="submit">
              {isWorking ? <Loader2 aria-hidden="true" className="h-5 w-5 animate-spin" /> : editingBankId ? <Save aria-hidden="true" className="h-5 w-5" /> : <Plus aria-hidden="true" className="h-5 w-5" />}
              {editingBankId ? "Guardar cambios" : "Crear banco"}
            </button>
            {editingBankId ? (
              <button className="secondary-button w-full md:w-fit md:px-5" disabled={isWorking} type="button" onClick={clearBankForm}>
                Cancelar edición
              </button>
            ) : null}
          </div>
        </form>
      </section>

      <section className="space-y-4">
        <div className="panel">
          <h2 className="panel-title">Seleccionar banco activo</h2>
          <p className="mt-2 text-sm text-[var(--text-muted)]">
            Usa el banco global institucional para el programa que publicará el seguimiento de Syllabus.
          </p>
          <form className="mt-4 space-y-4" onSubmit={handleSelectBank}>
            <OptionSelect
              label="Programa"
              options={options.programs}
              placeholder="Programa que usará el banco"
              value={programId}
              onChange={(value) => {
                setProgramId(value);
                onProgramChange(value);
              }}
            />
            <FormSelect
              label="Banco"
              value={selectedBankId}
              onChange={setSelectedBankId}
              options={[
                { value: "", label: "Selecciona el banco que quedará activo" },
                ...questionBanks.map((bank) => ({
                  value: String(bank.id),
                  label: `${bank.name} (${bank.bank_scope === "global" ? "Global" : "Programa"})`,
                })),
              ]}
            />
            <button className="secondary-button w-full" disabled={isWorking} type="submit">
              <CheckCircle2 aria-hidden="true" className="h-5 w-5" />
              Dejar activo para el programa
            </button>
          </form>
        </div>

        <div className="panel">
          <h2 className="panel-title">Bancos disponibles</h2>
          <div className="mt-4 space-y-3">
            {questionBanks.length ? (
              questionBanks.map((bank) => (
                <div className="rounded-md border border-[var(--border-soft)] p-3" key={bank.id}>
                  <div className="flex items-center gap-2">
                    <p className="text-sm font-semibold">{bank.name}</p>
                    {bank.selected ? <span className="status-pill">Activo</span> : null}
                  </div>
                  <p className="mt-1 text-xs text-[var(--text-muted)]">
                    {bank.bank_scope === "global" ? "Global" : bank.program_name || "Programa"} · {bank.creator_name}
                  </p>
                  <div className="mt-3 flex flex-wrap gap-2">
                    <button className="secondary-button min-h-9 px-3 text-xs" disabled={isWorking} type="button" onClick={() => startEditingBank(bank)}>
                      Editar
                    </button>
                    <button className="secondary-button min-h-9 px-3 text-xs" disabled={isWorking} type="button" onClick={() => void handleDeleteBank(bank)}>
                      <Trash2 aria-hidden="true" className="h-4 w-4" />
                      Eliminar
                    </button>
                  </div>
                </div>
              ))
            ) : (
              <EmptyState text="No hay bancos disponibles para este programa." />
            )}
          </div>
        </div>
      </section>
    </div>
  );
}

/**
 * Renders a dynamic question bank editor with categories and mixed question types.
 */
function QuestionBankBuilder({
  categories,
  categoryOptions,
  setCategories,
}: {
  categories: CategoryDraft[];
  categoryOptions: FilterOption[];
  setCategories: (categories: CategoryDraft[]) => void;
}) {
  /**
   * Updates one category draft by id.
   *
   * @param categoryId - Category draft identifier.
   * @param updater - Function that returns the updated category.
   */
  function updateCategory(categoryId: string, updater: (category: CategoryDraft) => CategoryDraft): void {
    setCategories(categories.map((category) => (category.id === categoryId ? updater(category) : category)));
  }

  /**
   * Removes one category while keeping at least one category on screen.
   *
   * @param categoryId - Category draft identifier.
   */
  function removeCategory(categoryId: string): void {
    if (categories.length === 1) {
      return;
    }
    setCategories(categories.filter((category) => category.id !== categoryId));
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-col gap-2 md:flex-row md:items-center md:justify-between">
        <div>
          <h3 className="text-sm font-bold">Categorías y preguntas</h3>
          <p className="mt-1 text-xs leading-5 text-[var(--text-muted)]">
            Puedes combinar preguntas de Sí/No, Falso/Verdadero, escala Alto/Medio/Bajo u otras opciones en el mismo banco.
          </p>
        </div>
        <button className="secondary-button px-4" type="button" onClick={() => setCategories([...categories, createEmptyCategoryDraft()])}>
          <Plus aria-hidden="true" className="h-4 w-4" />
          Añadir categoría
        </button>
      </div>

      {categories.map((category, categoryIndex) => (
        <div className="rounded-md border border-[var(--border-soft)] bg-[var(--surface-muted)] p-4" key={category.id}>
          <div className="flex items-start gap-3">
            <div className="flex-1">
              <FormSelect
                label={`Categoría ${categoryIndex + 1}`}
                options={[
                  { value: "", label: "Selecciona una categoría existente" },
                  ...categoryOptions.map((option) => ({ value: option.name, label: option.name })),
                ]}
                value={category.name}
                onChange={(value) => updateCategory(category.id, (current) => ({ ...current, name: value }))}
              />
            </div>
            <button
              aria-label="Eliminar categoría"
              className="icon-button mt-7"
              disabled={categories.length === 1}
              title="Eliminar categoría"
              type="button"
              onClick={() => removeCategory(category.id)}
            >
              <Trash2 aria-hidden="true" className="h-4 w-4" />
            </button>
          </div>

          <div className="mt-4 space-y-3">
            {category.questions.map((question, questionIndex) => (
              <div className="rounded-md border border-[var(--border-soft)] bg-[var(--surface)] p-3" key={question.id}>
                <div className="grid gap-3 lg:grid-cols-[1fr_220px_44px]">
                  <FormTextarea
                    label={`Pregunta ${questionIndex + 1}`}
                    placeholder="Ejemplo: ¿El syllabus presenta con claridad resultados de aprendizaje, evaluación y bibliografía?"
                    value={question.description}
                    onChange={(value) =>
                      updateCategory(category.id, (current) => ({
                        ...current,
                        questions: updateQuestion(current.questions, question.id, { description: value }),
                      }))
                    }
                  />
                  <FormSelect
                    label="Tipo"
                    value={question.questionType}
                    onChange={(value) =>
                      updateCategory(category.id, (current) => ({
                        ...current,
                        questions: updateQuestion(current.questions, question.id, {
                          questionType: value as QuestionType,
                          optionsText: defaultOptionsForQuestionType(value as QuestionType),
                        }),
                      }))
                    }
                    options={questionTypeOptions}
                  />
                  <button
                    aria-label="Eliminar pregunta"
                    className="icon-button mt-7"
                    disabled={category.questions.length === 1}
                    title="Eliminar pregunta"
                    type="button"
                    onClick={() =>
                      updateCategory(category.id, (current) => ({
                        ...current,
                        questions: current.questions.filter((item) => item.id !== question.id),
                      }))
                    }
                  >
                    <Trash2 aria-hidden="true" className="h-4 w-4" />
                  </button>
                </div>

                {question.questionType === "single_choice" || question.questionType === "multiple_choice" ? (
                  <FormTextarea
                    label="Opciones"
                    placeholder={"Escribe una opción por línea.\nEjemplo:\nAlto\nMedio\nBajo"}
                    value={question.optionsText}
                    onChange={(value) =>
                      updateCategory(category.id, (current) => ({
                        ...current,
                        questions: updateQuestion(current.questions, question.id, { optionsText: value }),
                      }))
                    }
                  />
                ) : null}
              </div>
            ))}
          </div>

          <button
            className="secondary-button mt-4 px-4"
            type="button"
            onClick={() =>
              updateCategory(category.id, (current) => ({
                ...current,
                questions: [...current.questions, createQuestionDraft()],
              }))
            }
          >
            <Plus aria-hidden="true" className="h-4 w-4" />
            Añadir pregunta
          </button>
        </div>
      ))}
    </div>
  );
}

/**
 * Renders survey publication workflows and survey summaries.
 */
function PublishSection({
  isWorking,
  options,
  questionBanks,
  selectedProgramId,
  session,
  surveys,
  onRefresh,
  onRun,
}: {
  isWorking: boolean;
  options: SyllabusFilterOptions;
  questionBanks: QuestionBankSummary[];
  selectedProgramId: string;
  session: AuthSession;
  surveys: SurveySummary[];
  onRefresh: () => Promise<void>;
  onRun: (action: () => Promise<void>) => Promise<void>;
}) {
  const defaultYear = String(new Date().getFullYear());
  const [programId, setProgramId] = useState(selectedProgramId);
  const [questionBankId, setQuestionBankId] = useState("");
  const [title, setTitle] = useState(`Seguimiento a Syllabus ${defaultYear}-1`);
  const [welcome, setWelcome] = useState("");
  const [year, setYear] = useState(defaultYear);
  const [period, setPeriod] = useState("1");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [editingSurveyId, setEditingSurveyId] = useState<number | null>(null);

  useEffect(() => {
    if (!editingSurveyId) {
      setProgramId(selectedProgramId);
    }
  }, [editingSurveyId, selectedProgramId]);

  /**
   * Publishes a new survey or updates editable metadata for an existing one.
   *
   * @param event - Browser form submit event.
   */
  async function handlePublish(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    await onRun(async () => {
      const payload = {
        title,
        welcome: welcome || null,
        year: requiredRangeNumber(year, 2000, 2100, "Digita un año académico válido."),
        period: requiredRangeNumber(period, 1, 4, "Selecciona un periodo académico válido."),
        start_date: startDate,
        end_date: endDate,
      };
      if (editingSurveyId) {
        await updateSurvey(editingSurveyId, payload);
        clearSurveyForm();
      } else {
        await publishSurvey({
          ...payload,
          question_bank_id: requiredNumber(questionBankId, "Selecciona un banco de preguntas."),
          program_id: requiredNumber(programId, "Selecciona un programa."),
          creator_id: session.user.id,
        });
      }
      await onRefresh();
    });
  }

  /** Loads one existing survey into the form for safe metadata editing. */
  function startEditingSurvey(survey: SurveySummary): void {
    setEditingSurveyId(survey.id);
    setProgramId(String(survey.program_id));
    setQuestionBankId("");
    setTitle(survey.title);
    setWelcome(survey.welcome ?? "");
    setYear(String(survey.year));
    setPeriod(String(survey.period));
    setStartDate(survey.start_date);
    setEndDate(survey.end_date);
  }

  /** Resets the form to publication mode. */
  function clearSurveyForm(): void {
    setEditingSurveyId(null);
    setProgramId(selectedProgramId);
    setQuestionBankId("");
    setTitle(`Seguimiento a Syllabus ${defaultYear}-1`);
    setWelcome("");
    setYear(defaultYear);
    setPeriod("1");
    setStartDate("");
    setEndDate("");
  }

  /** Closes a published survey after explicit confirmation. */
  async function handleUnpublish(survey: SurveySummary): Promise<void> {
    const confirmed = window.confirm(`¿Despublicar "${survey.title}"? Los estudiantes ya no la verán disponible.`);
    if (!confirmed) {
      return;
    }
    await onRun(async () => {
      await unpublishSurvey(survey.id);
      if (editingSurveyId === survey.id) {
        clearSurveyForm();
      }
      await onRefresh();
    });
  }

  return (
    <div className="grid gap-4 xl:grid-cols-[1fr_420px]">
      <section className="panel">
        <h2 className="panel-title">{editingSurveyId ? "Modificar encuesta" : "Publicar encuesta"}</h2>
        <p className="mt-2 text-sm text-[var(--text-muted)]">
          {editingSurveyId
            ? "Modifica título, mensaje y fechas. Las preguntas no se cambian aquí para proteger respuestas ya registradas."
            : "Publica una encuesta para un programa y periodo. Los estudiantes la responderán según sus grupos matriculados."}
        </p>
        <form className="mt-5 grid gap-4" onSubmit={handlePublish}>
          <div className="grid gap-4 md:grid-cols-2">
            <OptionSelect
              disabled={Boolean(editingSurveyId)}
              label="Programa"
              options={options.programs}
              placeholder="Programa al que aplicará la encuesta"
              value={programId}
              onChange={setProgramId}
            />
            <FormSelect
              disabled={Boolean(editingSurveyId)}
              label="Banco de preguntas"
              value={questionBankId}
              onChange={setQuestionBankId}
              required={!editingSurveyId}
              options={[
                { value: "", label: editingSurveyId ? "No se cambia al modificar" : "Selecciona el banco base" },
                ...questionBanks.map((bank) => ({ value: String(bank.id), label: bank.name })),
              ]}
            />
          </div>
          <FormInput
            label="Título de la encuesta"
            placeholder="Ejemplo: Seguimiento a Syllabus Ingeniería de Sistemas 2026-1"
            value={title}
            onChange={setTitle}
          />
          <FormTextarea
            label="Mensaje de bienvenida"
            placeholder="Explica al estudiante el objetivo, tiempo estimado y confidencialidad de la encuesta."
            required={false}
            value={welcome}
            onChange={setWelcome}
          />
          <div className="grid gap-4 md:grid-cols-4">
            <EditableAcademicPeriodFields
              period={period}
              year={year}
              setPeriod={setPeriod}
              setYear={setYear}
            />
            <FormInput label="Fecha inicio" placeholder="2026-02-01" type="date" value={startDate} onChange={setStartDate} />
            <FormInput label="Fecha cierre" placeholder="2026-06-15" type="date" value={endDate} onChange={setEndDate} />
          </div>
          <div className="flex flex-wrap gap-2">
            <button className="primary-button w-full md:w-fit md:px-5" disabled={isWorking} type="submit">
              {editingSurveyId ? <Save aria-hidden="true" className="h-5 w-5" /> : <Send aria-hidden="true" className="h-5 w-5" />}
              {editingSurveyId ? "Guardar cambios" : "Publicar encuesta"}
            </button>
            {editingSurveyId ? (
              <button className="secondary-button w-full md:w-fit md:px-5" disabled={isWorking} type="button" onClick={clearSurveyForm}>
                Cancelar edición
              </button>
            ) : null}
          </div>
        </form>
      </section>

      <section className="panel">
        <h2 className="panel-title">Encuestas recientes</h2>
        <div className="mt-4 space-y-3">
          {surveys.length ? (
            surveys.slice(0, 8).map((survey) => (
              <div className="rounded-md border border-[var(--border-soft)] p-3" key={survey.id}>
                <div className="flex items-start justify-between gap-3">
                  <p className="text-sm font-semibold">{survey.title}</p>
                  <span className="status-pill shrink-0">{surveyStatusLabel(survey.status)}</span>
                </div>
                <p className="mt-1 text-xs text-[var(--text-muted)]">
                  {survey.program_name} · {survey.year}-{survey.period} · {survey.start_date} a {survey.end_date}
                </p>
                <div className="mt-3 flex flex-wrap gap-2">
                  <button className="secondary-button min-h-9 px-3 text-xs" disabled={isWorking} type="button" onClick={() => startEditingSurvey(survey)}>
                    Editar
                  </button>
                  <button className="secondary-button min-h-9 px-3 text-xs" disabled={isWorking || survey.status === "closed"} type="button" onClick={() => void handleUnpublish(survey)}>
                    Despublicar
                  </button>
                </div>
              </div>
            ))
          ) : (
            <EmptyState text="Aún no hay encuestas publicadas para el programa seleccionado." />
          )}
        </div>
      </section>
    </div>
  );
}

/**
 * Renders semester tracking, SWOT, group analysis, and structural observation forms.
 */
function TrackingSection({
  isWorking,
  options,
  session,
  surveys,
  onRun,
}: {
  isWorking: boolean;
  options: SyllabusFilterOptions;
  session: AuthSession;
  surveys: SurveySummary[];
  onRun: (action: () => Promise<void>) => Promise<void>;
}) {
  const defaultYear = String(new Date().getFullYear());
  const [year, setYear] = useState(defaultYear);
  const [period, setPeriod] = useState("1");
  const [groupId, setGroupId] = useState("");
  const [compliance, setCompliance] = useState("");
  const [strategies, setStrategies] = useState("");
  const [deliverables, setDeliverables] = useState("");
  const [weeklyObservation, setWeeklyObservation] = useState("");
  const [strengths, setStrengths] = useState("");
  const [weaknesses, setWeaknesses] = useState("");
  const [opportunities, setOpportunities] = useState("");
  const [threats, setThreats] = useState("");
  const [surveyId, setSurveyId] = useState("");
  const [analysis, setAnalysis] = useState("");
  const [studentComments, setStudentComments] = useState("");
  const [structuralProgramId, setStructuralProgramId] = useState("");
  const [structuralSubjectId, setStructuralSubjectId] = useState("");
  const [instrumentApplied, setInstrumentApplied] = useState(false);
  const [offeredInPeriod, setOfferedInPeriod] = useState(true);
  const [cohortActive, setCohortActive] = useState(true);
  const [structuralObservation, setStructuralObservation] = useState("");
  const selectedGroup = options.groups.find((group) => String(group.id) === groupId);
  const structuralProgramValue = selectedGroup?.program_id ? String(selectedGroup.program_id) : structuralProgramId;
  const structuralSubjectValue = selectedGroup?.subject_id ? String(selectedGroup.subject_id) : structuralSubjectId;

  /**
   * Saves one semester syllabus tracking row.
   *
   * @param event - Browser form submit event.
   */
  async function handleSaveWeekly(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    await onRun(async () => {
      const complianceNumber = requiredRangeNumber(compliance, 0, 100, "El cumplimiento debe estar entre 0 y 100.");
      await saveWeeklyTracking({
        year: requiredRangeNumber(year, 2000, 2100, "Digita un año académico válido."),
        period: requiredRangeNumber(period, 1, 4, "Selecciona un periodo académico válido."),
        group_id: requiredNumber(groupId, "Selecciona un grupo."),
        week_number: 1,
        week_end_number: 24,
        completed: complianceNumber >= 100,
        compliance_percentage: complianceNumber,
        strategies_used: strategies || null,
        deliverables: deliverables || null,
        observation: weeklyObservation || null,
        created_by_user_id: session.user.id,
      });
    });
  }

  /**
   * Saves subject-level SWOT notes.
   *
   * @param event - Browser form submit event.
   */
  async function handleSaveQualitative(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    await onRun(async () => {
      await saveSubjectQualitative({
        year: requiredRangeNumber(year, 2000, 2100, "Digita un año académico válido."),
        period: requiredRangeNumber(period, 1, 4, "Selecciona un periodo académico válido."),
        group_id: requiredNumber(groupId, "Selecciona un grupo."),
        strengths: strengths || null,
        weaknesses: weaknesses || null,
        opportunities: opportunities || null,
        threats: threats || null,
        created_by_user_id: session.user.id,
      });
    });
  }

  /**
   * Saves qualitative analysis for one survey and group.
   *
   * @param event - Browser form submit event.
   */
  async function handleSaveAnalysis(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    await onRun(async () => {
      await saveGroupAnalysis(requiredNumber(surveyId, "Selecciona una encuesta."), {
        group_id: requiredNumber(groupId, "Selecciona el contexto de grupo para analizar."),
        analysis,
        student_comments: studentComments || null,
      });
    });
  }

  /**
   * Saves structural observation for a program and academic space.
   *
   * @param event - Browser form submit event.
   */
  async function handleSaveStructural(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    await onRun(async () => {
      await saveStructuralObservation({
        year: requiredRangeNumber(year, 2000, 2100, "Digita un año académico válido."),
        period: requiredRangeNumber(period, 1, 4, "Selecciona un periodo académico válido."),
        program_id: requiredNumber(structuralProgramValue, "Selecciona un grupo o programa."),
        subject_id: requiredNumber(structuralSubjectValue, "Selecciona un grupo o espacio académico."),
        instrument_applied: instrumentApplied,
        offered_in_period: offeredInPeriod,
        cohort_active: cohortActive,
        observation: structuralObservation || null,
        created_by_user_id: session.user.id,
      });
    });
  }

  return (
    <div className="space-y-4">
      <section className="panel">
        <h2 className="panel-title">Contexto de bitácora</h2>
        <p className="mt-2 text-sm text-[var(--text-muted)]">
          Esta selección se usa para la bitácora semestral del syllabus, DOFA del syllabus, análisis cualitativo del syllabus y observación estructural del syllabus.
        </p>
        <div className="mt-5">
          <TrackingBaseFields
            groupId={groupId}
            options={options}
            period={period}
            year={year}
            setGroupId={setGroupId}
            setPeriod={setPeriod}
            setYear={setYear}
          />
        </div>
        <div className="mt-4 grid gap-4 md:grid-cols-3">
          <ContextSummaryField label="Programa" value={selectedGroup?.program_name ?? "Se define al seleccionar grupo"} />
          <ContextSummaryField label="Espacio académico" value={selectedGroup?.subject_name ?? "Se define al seleccionar grupo"} />
          <ContextSummaryField label="Docente" value={selectedGroup?.teacher_name ?? "Se define al seleccionar grupo"} />
        </div>
      </section>

      <div className="grid gap-4 xl:grid-cols-2">
        <section className="panel">
          <h2 className="panel-title">Bitácora semestral del syllabus</h2>
          <form className="mt-5 grid gap-4" onSubmit={handleSaveWeekly}>
            <div className="grid gap-4 md:grid-cols-2">
              <FormInput label="Cumplimiento (%)" max={100} min={0} placeholder="Ejemplo: 85" type="number" value={compliance} onChange={setCompliance} />
              <ReadOnlyStatus label="Estado" value={Number(compliance) >= 100 ? "Completada" : "En avance"} />
            </div>
            <FormTextarea
              label="Estrategias del syllabus"
              placeholder="Describe estrategias previstas o ajustadas para desarrollar los contenidos y resultados de aprendizaje del syllabus."
              required={false}
              value={strategies}
              onChange={setStrategies}
            />
            <FormTextarea
              label="Entregables del syllabus"
              placeholder="Indica productos vinculados al syllabus: talleres, parciales, informes, ejercicios, proyectos, exposiciones, etc."
              required={false}
              value={deliverables}
              onChange={setDeliverables}
            />
            <FormTextarea
              label="Observación del syllabus"
              placeholder="Registra alertas, ajustes, avances o temas pendientes frente al cumplimiento semestral del syllabus."
              required={false}
              value={weeklyObservation}
              onChange={setWeeklyObservation}
            />
            <SaveButton disabled={isWorking} label="Guardar bitácora semestral" />
          </form>
        </section>

        <section className="panel">
          <h2 className="panel-title">Análisis DOFA del syllabus</h2>
          <form className="mt-5 grid gap-4" onSubmit={handleSaveQualitative}>
            <FormTextarea label="Fortalezas" placeholder="Aspectos del syllabus que funcionaron bien en el grupo." required={false} value={strengths} onChange={setStrengths} />
            <FormTextarea label="Debilidades" placeholder="Dificultades de planeación, tiempos, recursos o comprensión asociadas al syllabus." required={false} value={weaknesses} onChange={setWeaknesses} />
            <FormTextarea label="Oportunidades" placeholder="Mejoras posibles para contenidos, metodología, evaluación, recursos o pertinencia del syllabus." required={false} value={opportunities} onChange={setOpportunities} />
            <FormTextarea label="Amenazas" placeholder="Factores internos o externos que pueden afectar el cumplimiento o pertinencia del syllabus." required={false} value={threats} onChange={setThreats} />
            <SaveButton disabled={isWorking} label="Guardar DOFA" />
          </form>
        </section>

        <section className="panel">
          <h2 className="panel-title">Análisis cualitativo del syllabus</h2>
          <form className="mt-5 grid gap-4" onSubmit={handleSaveAnalysis}>
            <FormSelect
              label="Encuesta"
              value={surveyId}
              onChange={setSurveyId}
              options={[
                { value: "", label: "Selecciona la encuesta aplicada" },
                ...surveys.map((survey) => ({ value: String(survey.id), label: `${survey.title} · ${survey.year}-${survey.period}` })),
              ]}
            />
            <FormTextarea
              label="Análisis"
              placeholder="Resume patrones de respuesta sobre el syllabus, fortalezas, alertas y acciones sugeridas para este grupo."
              value={analysis}
              onChange={setAnalysis}
            />
            <FormTextarea
              label="Comentarios de estudiantes"
              placeholder="Incluye comentarios representativos o una síntesis cualitativa sin exponer información sensible."
              required={false}
              value={studentComments}
              onChange={setStudentComments}
            />
            <SaveButton disabled={isWorking} label="Guardar análisis" />
          </form>
        </section>

        <section className="panel">
          <h2 className="panel-title">Observación estructural del syllabus</h2>
          <p className="mt-2 text-sm text-[var(--text-muted)]">
            Usa esta sección para dejar trazabilidad del syllabus por programa y espacio académico: si el seguimiento se aplicó en esta app
            o con un instrumento externo, marca el instrumento como aplicado. Si no se aplicó, deja el check sin marcar y explica
            la razón.
          </p>
          <form className="mt-5 grid gap-4" onSubmit={handleSaveStructural}>
            <div className="grid gap-4 md:grid-cols-2">
              <ContextSummaryField label="Programa" value={selectedGroup?.program_name ?? "Selecciona grupo o define programa abajo"} />
              <ContextSummaryField label="Espacio académico" value={selectedGroup?.subject_name ?? "Selecciona grupo o define espacio abajo"} />
            </div>
            {!selectedGroup?.program_id || !selectedGroup?.subject_id ? (
              <div className="grid gap-4 md:grid-cols-2">
                <OptionSelect
                  label="Programa"
                  options={options.programs}
                  placeholder="Programa al que pertenece el espacio académico"
                  value={structuralProgramId}
                  onChange={setStructuralProgramId}
                />
                <OptionSelect
                  label="Espacio académico"
                  options={options.subjects}
                  placeholder="Asignatura o espacio académico observado"
                  value={structuralSubjectId}
                  onChange={setStructuralSubjectId}
                />
              </div>
            ) : null}
            <div className="grid gap-3 md:grid-cols-3">
              <CheckboxField checked={instrumentApplied} label="Instrumento aplicado o evidencia externa recibida" onChange={setInstrumentApplied} />
              <CheckboxField checked={offeredInPeriod} label="Ofertado en el periodo" onChange={setOfferedInPeriod} />
              <CheckboxField checked={cohortActive} label="Cohorte activa" onChange={setCohortActive} />
            </div>
            <FormTextarea
              label="Observación del syllabus"
              placeholder="Ejemplo: el instrumento de seguimiento del syllabus se aplicó fuera de la plataforma y se entregó matriz de resultados. Si no se aplicó, explica la causa: grupo no ofertado, cohorte inactiva, cambio de responsable, etc."
              required={false}
              value={structuralObservation}
              onChange={setStructuralObservation}
            />
            <SaveButton disabled={isWorking} label="Guardar observación" />
          </form>
        </section>
      </div>
    </div>
  );
}

/**
 * Renders report filters and the Word report download action.
 */
function ReportsSection({
  dashboard,
  filters,
  includeAttachments,
  isWorking,
  options,
  setFilters,
  setIncludeAttachments,
  onDownloadReport,
  onApplyFilters,
  onResetFilters,
}: {
  dashboard: SyllabusDashboard | null;
  filters: FilterFormState;
  includeAttachments: boolean;
  isWorking: boolean;
  options: SyllabusFilterOptions;
  setFilters: (filters: FilterFormState) => void;
  setIncludeAttachments: (value: boolean) => void;
  onDownloadReport: () => Promise<void>;
  onApplyFilters: (event: FormEvent<HTMLFormElement>) => void;
  onResetFilters: () => Promise<void>;
}) {
  return (
    <div className="grid gap-4 xl:grid-cols-[320px_1fr]">
      <FilterPanel
        filters={filters}
        options={options}
        isWorking={isWorking}
        setFilters={setFilters}
        onReset={onResetFilters}
        onSubmit={onApplyFilters}
      />
      <section className="panel">
        <div className="flex flex-col gap-3 md:flex-row md:items-start md:justify-between">
          <div>
            <h2 className="panel-title">Reporte Word</h2>
            <p className="mt-2 text-sm text-[var(--text-muted)]">
              El reporte usa los mismos filtros del dashboard y conserva el formato institucional configurado en backend.
              Si marcas adjuntos, se descargará un ZIP; en Syllabus se incluirá el manifiesto y el Word, y quedará listo
              para futuras evidencias físicas.
            </p>
            <label className="mt-4 flex items-start gap-3 rounded-md border border-[var(--border-soft)] bg-[var(--surface-muted)] px-3 py-3 text-sm">
              <input
                checked={includeAttachments}
                className="mt-1 h-4 w-4 accent-[var(--brand-accent)]"
                type="checkbox"
                onChange={(event) => setIncludeAttachments(event.target.checked)}
              />
              <span>
                <span className="block font-semibold text-[var(--text-primary)]">Descargar con adjuntos</span>
                <span className="text-[var(--text-muted)]">Incluye el Word y el manifiesto de evidencias del paquete.</span>
              </span>
            </label>
          </div>
          <button className="primary-button px-5" disabled={isWorking} type="button" onClick={() => void onDownloadReport()}>
            <Download aria-hidden="true" className="h-5 w-5" />
            {includeAttachments ? "Descargar ZIP" : "Descargar Word"}
          </button>
        </div>
        <div className="mt-6 grid gap-4 md:grid-cols-3">
          <MetricCard label="Respuestas" value={dashboard?.kpis.answers_count ?? 0} />
          <MetricCard label="Estudiantes" value={dashboard?.kpis.students_answered ?? 0} />
          <MetricCard label="Bitácoras semestrales" value={dashboard?.tracking_report.weekly_tracking.length ?? 0} />
        </div>
      </section>
    </div>
  );
}

/**
 * Renders the shared dashboard/report filter form.
 */
function FilterPanel({
  filters,
  options,
  isWorking,
  setFilters,
  onReset,
  onSubmit,
}: {
  filters: FilterFormState;
  options: SyllabusFilterOptions;
  isWorking: boolean;
  setFilters: (filters: FilterFormState) => void;
  onReset: () => Promise<void>;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
}) {
  const filteredGroups = getScopedGroupOptions(options.groups, filters);

  /**
   * Updates one filter field.
   *
   * @param key - Filter key to update.
   * @param value - New field value.
   */
  function updateFilter(key: keyof FilterFormState, value: string): void {
    const nextFilters = { ...filters, [key]: value };
    if (key === "year") {
      nextFilters.period = "";
      nextFilters.group_id = "";
    }
    if (key === "program_id" || key === "subject_id") {
      nextFilters.group_id = "";
    }
    setFilters(nextFilters);
  }

  return (
    <form className="panel h-fit space-y-4" onSubmit={onSubmit}>
      <h2 className="panel-title">Filtros</h2>
      <FormSelect
        label="Año"
        options={[
          { value: "", label: "Todos los años disponibles" },
          ...buildAcademicYearOptions(options),
        ]}
        required={false}
        value={filters.year}
        onChange={(value) => updateFilter("year", value)}
      />
      <FormSelect
        label="Periodo"
        options={[
          { value: "", label: "Todos los periodos disponibles" },
          ...buildAcademicPeriodOptions(options, filters.year),
        ]}
        required={false}
        value={filters.period}
        onChange={(value) => updateFilter("period", value)}
      />
      <OptionSelect label="Programa" options={options.programs} placeholder="Todos los programas de tu alcance" required={false} value={filters.program_id} onChange={(value) => updateFilter("program_id", value)} />
      <OptionSelect label="Espacio académico" options={options.subjects} placeholder="Todos los espacios académicos" required={false} value={filters.subject_id} onChange={(value) => updateFilter("subject_id", value)} />
      <OptionSelect label="Grupo" options={filteredGroups} placeholder="Todos los grupos" required={false} value={filters.group_id} onChange={(value) => updateFilter("group_id", value)} />
      <OptionSelect label="Responsable académico" options={options.teachers} placeholder="Todos los responsables" required={false} value={filters.teacher_id} onChange={(value) => updateFilter("teacher_id", value)} />
      <OptionSelect label="Categoría" options={options.categories} placeholder="Todas las categorías" required={false} value={filters.category_id} onChange={(value) => updateFilter("category_id", value)} />
      <div className="grid gap-2">
        <button className="primary-button w-full" disabled={isWorking} type="submit">
          <BarChart3 aria-hidden="true" className="h-5 w-5" />
          Aplicar filtros
        </button>
        <button className="secondary-button w-full" disabled={isWorking} type="button" onClick={() => void onReset()}>
          <RotateCcw aria-hidden="true" className="h-5 w-5" />
          Limpiar filtros
        </button>
      </div>
    </form>
  );
}

/**
 * Renders common year, period, and group fields used by tracking forms.
 */
function TrackingBaseFields({
  groupId,
  options,
  period,
  year,
  setGroupId,
  setPeriod,
  setYear,
}: {
  groupId: string;
  options: SyllabusFilterOptions;
  period: string;
  year: string;
  setGroupId: (value: string) => void;
  setPeriod: (value: string) => void;
  setYear: (value: string) => void;
}) {
  /**
   * Updates the shared group context and copies its academic period when available.
   *
   * @param value - Selected group identifier.
   */
  function handleGroupChange(value: string): void {
    const group = options.groups.find((item) => String(item.id) === value);
    setGroupId(value);
    if (group?.year) {
      setYear(String(group.year));
    }
    if (group?.period) {
      setPeriod(String(group.period));
    }
  }

  return (
    <div className="grid gap-4 md:grid-cols-3">
      <EditableAcademicPeriodFields
        period={period}
        year={year}
        setPeriod={(value) => {
          setPeriod(value);
        }}
        setYear={(value) => {
          setYear(value);
        }}
      />
      <OptionSelect label="Grupo" options={options.groups} placeholder="Selecciona el grupo del syllabus" value={groupId} onChange={handleGroupChange} />
    </div>
  );
}

/**
 * Displays read-only context values resolved from the selected group.
 */
function ContextSummaryField({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <FormLabel label={label} required={false} />
      <div className="form-input flex items-center text-sm text-[var(--text-muted)]">{value}</div>
    </div>
  );
}

/**
 * Renders editable academic period fields used when creating new records.
 */
function EditableAcademicPeriodFields({
  period,
  year,
  setPeriod,
  setYear,
}: {
  period: string;
  year: string;
  setPeriod: (value: string) => void;
  setYear: (value: string) => void;
}) {
  return (
    <>
      <FormInput
        label="Año"
        max={2100}
        min={2000}
        placeholder="Ejemplo: 2026"
        step={1}
        type="number"
        value={year}
        onChange={setYear}
      />
      <FormSelect
        label="Periodo"
        options={[
          { value: "", label: "Selecciona el periodo académico" },
          ...buildAcademicPeriodChoices(),
        ]}
        value={period}
        onChange={setPeriod}
      />
    </>
  );
}

/**
 * Displays a metric value inside a panel.
 */
function MetricCard({ label, value }: { label: string; value: number | string }) {
  return (
    <article className="panel">
      <p className="text-sm font-medium text-[var(--text-muted)]">{label}</p>
      <p className="mt-3 text-2xl font-semibold">{value}</p>
    </article>
  );
}

/**
 * Displays a basic table for report previews.
 */
function DataTable({ headers, rows, emptyText }: { headers: string[]; rows: string[][]; emptyText: string }) {
  if (!rows.length) {
    return <EmptyState text={emptyText} />;
  }

  return (
    <div className="mt-4 overflow-x-auto">
      <table className="min-w-full text-left text-sm">
        <thead className="text-xs uppercase text-[var(--text-muted)]">
          <tr>
            {headers.map((header) => (
              <th className="border-b border-[var(--border-soft)] px-3 py-2 font-semibold" key={header}>
                {header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.join("-")} className="border-b border-[var(--border-soft)] last:border-0">
              {row.map((cell, index) => (
                <td className="max-w-xs px-3 py-3 text-[var(--text-muted)]" key={`${cell}-${index}`}>
                  {cell}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/**
 * Displays a tab button for the Syllabus module.
 */
function TabButton({ active, label, onClick }: { active: boolean; label: string; onClick: () => void }) {
  return (
    <button className={`tab-button ${active ? "tab-button-active" : ""}`} type="button" onClick={onClick}>
      {label}
    </button>
  );
}

/**
 * Displays an input with label and placeholder.
 */
function FormInput({
  label,
  max,
  min,
  placeholder,
  required = true,
  step,
  type = "text",
  value,
  onChange,
}: {
  label: string;
  max?: number;
  min?: number;
  placeholder: string;
  required?: boolean;
  step?: number | string;
  type?: string;
  value: string;
  onChange: (value: string) => void;
}) {
  return (
    <label className="block">
      <FormLabel label={label} required={required} />
      <input
        className="form-input"
        max={max}
        min={min}
        placeholder={placeholder}
        required={required}
        step={step}
        type={type}
        value={value}
        onChange={(event) => onChange(event.target.value)}
      />
    </label>
  );
}

/**
 * Displays a textarea with guidance placeholder.
 */
function FormTextarea({
  label,
  placeholder,
  required = true,
  value,
  onChange,
}: {
  label: string;
  placeholder: string;
  required?: boolean;
  value: string;
  onChange: (value: string) => void;
}) {
  return (
    <label className="block">
      <FormLabel label={label} required={required} />
      <textarea
        className="form-input min-h-28 resize-y"
        placeholder={placeholder}
        required={required}
        value={value}
        onChange={(event) => onChange(event.target.value)}
      />
    </label>
  );
}

/**
 * Displays a select field from simple value/label pairs.
 */
function FormSelect({
  disabled = false,
  label,
  options,
  required = true,
  value,
  onChange,
}: {
  disabled?: boolean;
  label: string;
  options: Array<{ value: string; label: string }>;
  required?: boolean;
  value: string;
  onChange: (value: string) => void;
}) {
  return (
    <label className="block">
      <FormLabel label={label} required={required} />
      <select className="form-input form-select" disabled={disabled} required={required} value={value} onChange={(event) => onChange(event.target.value)}>
        {options.map((option) => (
          <option key={`${option.value}-${option.label}`} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
    </label>
  );
}

/**
 * Displays a select field backed by API filter options.
 */
function OptionSelect({
  disabled = false,
  label,
  options,
  placeholder,
  required = true,
  value,
  onChange,
}: {
  disabled?: boolean;
  label: string;
  options: FilterOption[];
  placeholder: string;
  required?: boolean;
  value: string;
  onChange: (value: string) => void;
}) {
  return (
    <FormSelect
      disabled={disabled}
      label={label}
      required={required}
      value={value}
      onChange={onChange}
      options={[
        { value: "", label: placeholder },
        ...options.map((option) => ({
          value: String(option.id),
          label: formatFilterOptionLabel(option),
        })),
      ]}
    />
  );
}

/**
 * Displays a form label and marks required fields with an asterisk.
 */
function FormLabel({ label, required }: { label: string; required: boolean }) {
  return (
    <span className="form-label">
      {label}
      {required ? <span className="required-mark" aria-hidden="true"> *</span> : null}
    </span>
  );
}

/**
 * Displays an automatically calculated non-editable status.
 */
function ReadOnlyStatus({ label, value }: { label: string; value: string }) {
  return (
    <div className="block">
      <FormLabel label={label} required={false} />
      <div className="flex min-h-12 items-center rounded-md border border-[var(--border-soft)] bg-[var(--surface-muted)] px-3">
        <span className="status-pill">{value}</span>
      </div>
    </div>
  );
}

/**
 * Displays a checkbox with a clear label.
 */
function CheckboxField({ checked, label, onChange }: { checked: boolean; label: string; onChange: (value: boolean) => void }) {
  return (
    <label className="flex min-h-12 items-center gap-3 rounded-md border border-[var(--border-soft)] px-3 py-2 text-sm font-medium">
      <input className="h-4 w-4 accent-[var(--brand-info)]" checked={checked} type="checkbox" onChange={(event) => onChange(event.target.checked)} />
      <span>{label}</span>
    </label>
  );
}

/**
 * Displays a standard save button.
 */
function SaveButton({ disabled, label }: { disabled: boolean; label: string }) {
  return (
    <button className="primary-button w-full md:w-fit md:px-5" disabled={disabled} type="submit">
      <Save aria-hidden="true" className="h-5 w-5" />
      {label}
    </button>
  );
}

/**
 * Displays success and error feedback.
 */
function Feedback({ error, message, onDismiss }: { error: string | null; message: string | null; onDismiss: () => void }) {
  if (!error && !message) {
    return null;
  }

  return (
    <div className={`flex items-start justify-between gap-3 rounded-md border px-4 py-3 text-sm ${error ? "border-red-300 bg-red-50 text-red-700 dark:border-red-900/60 dark:bg-red-950/40 dark:text-red-200" : "border-emerald-300 bg-emerald-50 text-emerald-800 dark:border-emerald-900/60 dark:bg-emerald-950/40 dark:text-emerald-200"}`}>
      <span>{error || message}</span>
      <button aria-label="Cerrar mensaje" className="rounded p-1 hover:bg-black/5 dark:hover:bg-white/10" type="button" onClick={onDismiss}>
        <X aria-hidden="true" className="h-4 w-4" />
      </button>
    </div>
  );
}

/**
 * Displays a friendly empty state.
 */
function EmptyState({ text }: { text: string }) {
  return (
    <div className="mt-4 rounded-md border border-dashed border-[var(--border-strong)] bg-[var(--surface-muted)] px-4 py-8 text-center text-sm text-[var(--text-muted)]">
      {text}
    </div>
  );
}

/**
 * Displays loading state while initial module data is fetched.
 */
function LoadingPanel() {
  return (
    <section className="panel grid min-h-80 place-items-center">
      <div className="text-center">
        <Loader2 aria-hidden="true" className="mx-auto h-8 w-8 animate-spin text-[var(--brand-info)]" />
        <p className="mt-3 text-sm font-medium text-[var(--text-muted)]">Cargando módulo de Syllabus...</p>
      </div>
    </section>
  );
}

/**
 * Creates the initial editable question bank structure.
 */
function createDefaultQuestionCategories(): CategoryDraft[] {
  const defaultCategoryName = SYLLABUS_QUESTION_CATEGORY_OPTIONS[0]?.name ?? "";
  return [
    {
      id: createDraftId(),
      name: defaultCategoryName,
      questions: [
        createQuestionDraft("¿El syllabus fue presentado y socializado al inicio del periodo académico?", "yes_no"),
        createQuestionDraft(
          "¿Las actividades desarrolladas corresponden a los temas y resultados definidos en el syllabus?",
          "yes_no",
        ),
        createQuestionDraft(
          "Seleccione el nivel de claridad y pertinencia del syllabus para orientar el trabajo del curso.",
          "single_choice",
          "Alto\nMedio\nBajo",
        ),
      ],
    },
  ];
}

/**
 * Creates an empty category draft.
 */
function createEmptyCategoryDraft(): CategoryDraft {
  return {
    id: createDraftId(),
    name: "",
    questions: [createQuestionDraft()],
  };
}

/**
 * Creates one editable question draft.
 */
function createQuestionDraft(description = "", questionType: QuestionType = "yes_no", optionsText = ""): QuestionDraft {
  return {
    id: createDraftId(),
    description,
    questionType,
    optionsText: optionsText || defaultOptionsForQuestionType(questionType),
  };
}

/**
 * Updates one question draft inside a category.
 */
function updateQuestion(questions: QuestionDraft[], questionId: string, patch: Partial<QuestionDraft>): QuestionDraft[] {
  return questions.map((question) => (question.id === questionId ? { ...question, ...patch } : question));
}

/**
 * Builds the backend payload categories from editable drafts.
 */
function buildQuestionBankCategories(categories: CategoryDraft[]): QuestionBankCreateRequest["categories"] {
  const payload = categories
    .map((category, categoryIndex) => ({
      name: category.name.trim(),
      display_order: categoryIndex + 1,
      questions: category.questions
        .map((question, questionIndex) => ({
          description: question.description.trim(),
          question_type: question.questionType,
          single_answer: question.questionType !== "multiple_choice",
          display_order: questionIndex + 1,
          options: parseQuestionOptions(question),
        }))
        .filter((question) => question.description),
    }))
    .filter((category) => category.name && category.questions.length);

  if (!payload.length) {
    throw new Error("Agrega al menos una categoría con una pregunta.");
  }
  return payload;
}

/**
 * Parses custom options for choice-based questions.
 */
function parseQuestionOptions(question: QuestionDraft): QuestionBankCreateRequest["categories"][number]["questions"][number]["options"] {
  if (question.questionType === "yes_no" || question.questionType === "true_false") {
    return [];
  }
  const options = question.optionsText
    .split("\n")
    .map((option) => option.trim())
    .filter(Boolean)
    .map((option, index) => ({ label: option, value: option, display_order: index + 1 }));
  if (!options.length) {
    throw new Error("Las preguntas de selección deben tener al menos una opción.");
  }
  return options;
}

/**
 * Returns useful default options when the selected type requires them.
 */
function defaultOptionsForQuestionType(questionType: QuestionType): string {
  if (questionType === "single_choice" || questionType === "multiple_choice") {
    return "Alto\nMedio\nBajo";
  }
  return "";
}

/**
 * Creates a stable-enough local draft id for dynamic form rows.
 */
function createDraftId(): string {
  return `${Date.now()}-${Math.random().toString(36).slice(2)}`;
}

/**
 * Builds selectable academic years from existing backend group data.
 */
function buildAcademicYearOptions(options: SyllabusFilterOptions): Array<{ value: string; label: string }> {
  const years = [...new Set(options.groups.map((group) => group.year).filter(isNumber))].sort((a, b) => b - a);
  return years.map((year) => ({ value: String(year), label: String(year) }));
}

/**
 * Builds selectable academic periods from existing backend group data.
 */
function buildAcademicPeriodOptions(
  options: SyllabusFilterOptions,
  selectedYear: string,
): Array<{ value: string; label: string }> {
  const periods = [
    ...new Set(
      options.groups
        .filter((group) => !selectedYear || String(group.year) === selectedYear)
        .map((group) => group.period)
        .filter(isNumber),
    ),
  ].sort((a, b) => a - b);
  return periods.map((period) => ({ value: String(period), label: `Periodo ${period}` }));
}

/**
 * Builds controlled academic period values accepted by the backend.
 */
function buildAcademicPeriodChoices(): Array<{ value: string; label: string }> {
  return [1, 2, 3, 4].map((period) => ({ value: String(period), label: `Periodo ${period}` }));
}

/**
 * Converts filter form strings into numeric API filters.
 */
function toDashboardFilters(filters: FilterFormState): SyllabusDashboardFilters {
  return {
    survey_id: toOptionalNumber(filters.survey_id),
    year: toOptionalNumber(filters.year),
    period: toOptionalNumber(filters.period),
    program_id: toOptionalNumber(filters.program_id),
    subject_id: toOptionalNumber(filters.subject_id),
    group_id: toOptionalNumber(filters.group_id),
    teacher_id: toOptionalNumber(filters.teacher_id),
    category_id: toOptionalNumber(filters.category_id),
  };
}

/**
 * Converts a string to number or undefined.
 */
function toOptionalNumber(value: string): number | undefined {
  if (!value) {
    return undefined;
  }
  const numericValue = Number(value);
  return Number.isFinite(numericValue) ? numericValue : undefined;
}

/**
 * Converts a required form value to number or raises a readable error.
 */
function requiredNumber(value: string, message: string): number {
  const numericValue = toOptionalNumber(value);
  if (numericValue === undefined) {
    throw new Error(message);
  }
  return numericValue;
}

/**
 * Converts and validates a required number inside an inclusive range.
 */
function requiredRangeNumber(value: string, min: number, max: number, message: string): number {
  const numericValue = requiredNumber(value, message);
  if (numericValue < min || numericValue > max) {
    throw new Error(message);
  }
  return numericValue;
}

/**
 * Narrows group options using the selected program or subject filters.
 */
function getScopedGroupOptions(groups: FilterOption[], filters: FilterFormState): FilterOption[] {
  return groups.filter((group) => {
    if (filters.program_id && group.program_id && String(group.program_id) !== filters.program_id) {
      return false;
    }
    if (filters.subject_id && group.subject_id && String(group.subject_id) !== filters.subject_id) {
      return false;
    }
    return true;
  });
}

/**
 * Formats filter option labels with enough context to avoid ambiguous group names.
 */
function formatFilterOptionLabel(option: FilterOption): string {
  if (option.subject_name) {
    const period = option.year && option.period ? ` · ${option.year}-${option.period}` : "";
    return `${option.subject_name} · Grupo ${option.name}${period}`;
  }
  if (option.semester) {
    return `${option.name} · Semestre ${option.semester}`;
  }
  return option.name;
}

/**
 * Formats an API date-time value for user-facing messages.
 */
function formatDateTime(value: string): string {
  return new Intl.DateTimeFormat("es-CO", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}

/**
 * Checks whether a nullable value is a finite number.
 */
function isNumber(value: number | undefined): value is number {
  return typeof value === "number" && Number.isFinite(value);
}

/**
 * Extracts a readable error message.
 */
function getMessage(error: unknown): string {
  if (!(error instanceof Error)) {
    return "No fue posible completar la acción.";
  }
  const message = error.message;
  const friendlyMessages: Record<string, string> = {
    "Failed to fetch": "No fue posible conectar con el servidor. Verifica que el backend esté encendido e intenta de nuevo.",
    "The request could not be completed.": "No fue posible completar la solicitud. Revisa los datos e intenta de nuevo.",
    "Only Director DEA can create Syllabus question banks.": "Solo Dirección de Enseñanza y Aprendizaje puede crear bancos globales de preguntas de Syllabus.",
    "Only Director DEA can manage Syllabus question banks.": "Solo Dirección de Enseñanza y Aprendizaje puede editar o eliminar bancos globales de preguntas de Syllabus.",
    "Syllabus question banks must be global.": "Los bancos de preguntas de Syllabus deben ser globales.",
    "Syllabus programs can only use global question banks.": "Los programas solo pueden usar el banco global de preguntas de Syllabus.",
    "Question bank categories must evaluate the syllabus, its contents, and thematic relevance.": "Las categorías del banco deben evaluar el syllabus, sus contenidos y pertinencia temática.",
    "Compliance percentage must be between 0 and 100.": "El cumplimiento debe estar entre 0 y 100.",
    "This survey has already been answered for this group. Ask an authorized user to reopen the attempt if support is needed.":
      "Esta encuesta ya fue diligenciada para este grupo. Solicita habilitación si hubo un problema de soporte.",
  };
  return friendlyMessages[message] ?? message;
}
