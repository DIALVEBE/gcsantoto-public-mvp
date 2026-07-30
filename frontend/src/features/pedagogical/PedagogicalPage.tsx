import {
  BarChart3,
  BookOpenText,
  ClipboardList,
  Download,
  FileUp,
  Loader2,
  RefreshCw,
  RotateCcw,
  Save,
  UploadCloud,
  X,
} from "lucide-react";
import { FormEvent, useEffect, useMemo, useState } from "react";

import {
  createClassroomProject,
  createPedagogicalRecord,
  downloadPedagogicalWordReport,
  getPedagogicalDashboard,
  getPedagogicalFilters,
  listPedagogicalStrategies,
  uploadClassroomProjectEvidence,
  uploadPedagogicalEvidence,
} from "./pedagogical-api";
import { EVIDENCE_FILE_SIZE_HELP_TEXT, assertEvidenceFileSize } from "../../lib/evidence";
import { buildNormalizedRoleSet, getNormalizedUserRoles, roleSetIntersects } from "../../lib/roles";
import type { AuthSession } from "../../types/auth";
import type {
  PedagogicalDashboard,
  PedagogicalDashboardFilters,
  PedagogicalFilterOption,
  PedagogicalFilterOptions,
  PedagogicalStrategy,
} from "../../types/pedagogical";

type PedagogicalPageProps = {
  session: AuthSession;
};

type PedagogicalTab = "dashboard" | "capture" | "catalog" | "reports";

type FilterFormState = {
  year: string;
  period: string;
  headquarter_id: string;
  division_id: string;
  faculty_id: string;
  formation_level_id: string;
  program_id: string;
  semester: string;
  subject_id: string;
  group_id: string;
  teacher_id: string;
  strategy_id: string;
};

type EntryFormState = {
  year: string;
  period: string;
  group_id: string;
  strategy_ids: string[];
  other_strategy_detail: string;
  goal: string;
  description: string;
  population: string;
  obtained_results: string;
  support_resource: string;
  high_result: string;
  medium_result: string;
  low_result: string;
  uses_classroom_project: boolean;
};

type ProjectFormState = {
  year: string;
  period: string;
  group_id: string;
  project: string;
  implementation: string;
  high_result: string;
  medium_result: string;
  low_result: string;
  evidence: string;
};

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

const ENTRY_ROLES = buildNormalizedRoleSet(["Docente"]);

const defaultFilters: FilterFormState = {
  year: "",
  period: "",
  headquarter_id: "",
  division_id: "",
  faculty_id: "",
  formation_level_id: "",
  program_id: "",
  semester: "",
  subject_id: "",
  group_id: "",
  teacher_id: "",
  strategy_id: "",
};

/**
 * Builds an empty pedagogical strategy entry form.
 *
 * @returns Empty entry form state.
 */
function buildDefaultEntryForm(): EntryFormState {
  return {
    year: String(new Date().getFullYear()),
    period: "1",
    group_id: "",
    strategy_ids: [],
    other_strategy_detail: "",
    goal: "",
    description: "",
    population: "",
    obtained_results: "",
    support_resource: "",
    high_result: "",
    medium_result: "",
    low_result: "",
    uses_classroom_project: false,
  };
}

/**
 * Builds an empty classroom project form.
 *
 * @returns Empty project form state.
 */
function buildDefaultProjectForm(): ProjectFormState {
  return {
    year: String(new Date().getFullYear()),
    period: "1",
    group_id: "",
    project: "",
    implementation: "",
    high_result: "",
    medium_result: "",
    low_result: "",
    evidence: "",
  };
}

/**
 * Renders the functional Pedagogical and Didactic Strategies module.
 *
 * @param props - Current authenticated session.
 */
export function PedagogicalPage({ session }: PedagogicalPageProps) {
  const [activeTab, setActiveTab] = useState<PedagogicalTab>("dashboard");
  const [filters, setFilters] = useState<FilterFormState>(defaultFilters);
  const [filterOptions, setFilterOptions] = useState<PedagogicalFilterOptions | null>(null);
  const [strategies, setStrategies] = useState<PedagogicalStrategy[]>([]);
  const [dashboard, setDashboard] = useState<PedagogicalDashboard | null>(null);
  const [entryForm, setEntryForm] = useState<EntryFormState>(() => buildDefaultEntryForm());
  const [projectForm, setProjectForm] = useState<ProjectFormState>(() => buildDefaultProjectForm());
  const [latestRecordIdForEvidence, setLatestRecordIdForEvidence] = useState<number | null>(null);
  const [latestProjectIdForEvidence, setLatestProjectIdForEvidence] = useState<number | null>(null);
  const [evidenceFile, setEvidenceFile] = useState<File | null>(null);
  const [projectEvidenceFile, setProjectEvidenceFile] = useState<File | null>(null);
  const [includeReportAttachments, setIncludeReportAttachments] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [isWorking, setIsWorking] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const roleNames = useMemo(() => getNormalizedUserRoles(session.user.roles), [session.user.roles]);
  const canConsult = roleSetIntersects(roleNames, CONSULT_ROLES);
  const canCapture = roleSetIntersects(roleNames, ENTRY_ROLES);

  useEffect(() => {
    let isMounted = true;

    /**
     * Loads initial module data for the authenticated scope.
     */
    async function loadInitialModuleData(): Promise<void> {
      setIsLoading(true);
      setError(null);
      if (!canConsult) {
        setIsLoading(false);
        return;
      }
      try {
        const [nextFilterOptions, nextStrategies, nextDashboard] = await Promise.all([
          getPedagogicalFilters(),
          listPedagogicalStrategies(),
          getPedagogicalDashboard(toDashboardFilters(defaultFilters)),
        ]);
        if (!isMounted) {
          return;
        }
        setFilterOptions(nextFilterOptions);
        setStrategies(nextStrategies);
        setDashboard(nextDashboard);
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
  }, [canConsult]);

  /**
   * Reloads filters, catalog, and dashboard data.
   */
  async function loadInitialData(): Promise<void> {
    setIsLoading(true);
    setError(null);
    try {
      const [nextFilterOptions, nextStrategies, nextDashboard] = await Promise.all([
        getPedagogicalFilters(),
        listPedagogicalStrategies(),
        getPedagogicalDashboard(toDashboardFilters(filters)),
      ]);
      setFilterOptions(nextFilterOptions);
      setStrategies(nextStrategies);
      setDashboard(nextDashboard);
    } catch (requestError) {
      setError(getMessage(requestError));
    } finally {
      setIsLoading(false);
    }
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
    } catch (requestError) {
      setError(getMessage(requestError));
    } finally {
      setIsWorking(false);
    }
  }

  /**
   * Applies dashboard and report filters selected by the user.
   *
   * @param event - Browser form submit event.
   */
  async function handleApplyFilters(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    await runWork(async () => {
      const nextDashboard = await getPedagogicalDashboard(toDashboardFilters(filters));
      setDashboard(nextDashboard);
      setMessage("Filtros aplicados correctamente.");
    });
  }

  /**
   * Clears dashboard filters and reloads the role-scoped view.
   */
  async function handleResetFilters(): Promise<void> {
    setFilters(defaultFilters);
    await runWork(async () => {
      const nextDashboard = await getPedagogicalDashboard(toDashboardFilters(defaultFilters));
      setDashboard(nextDashboard);
      setMessage("Filtros limpiados. Se muestra de nuevo la información disponible para tu rol.");
    });
  }

  /**
   * Creates one pedagogical strategy record for the selected group.
   *
   * @param event - Browser form submit event.
   */
  async function handleCreateRecord(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    await runWork(async () => {
      const selectedStrategies = strategies.filter((strategy) => entryForm.strategy_ids.includes(String(strategy.id)));
      const high = requiredRangeNumber(entryForm.high_result, 0, 100, "El porcentaje alto debe estar entre 0 y 100.");
      const medium = requiredRangeNumber(entryForm.medium_result, 0, 100, "El porcentaje medio debe estar entre 0 y 100.");
      const low = requiredRangeNumber(entryForm.low_result, 0, 100, "El porcentaje bajo debe estar entre 0 y 100.");
      if (high + medium + low > 100) {
        throw new Error("La suma de Alto, Medio y Bajo no puede superar 100%.");
      }
      if (selectedStrategies.some((strategy) => strategy.requires_custom_detail) && !entryForm.other_strategy_detail.trim()) {
        throw new Error("Describe cuál fue la estrategia usada cuando seleccionas Otra estrategia.");
      }

      const created = await createPedagogicalRecord({
        year: requiredRangeNumber(entryForm.year, 2000, 2100, "Selecciona un año académico válido."),
        period: requiredRangeNumber(entryForm.period, 1, 4, "Selecciona un periodo académico válido."),
        group_id: requiredNumber(entryForm.group_id, "Selecciona el grupo académico."),
        strategy_ids: requiredNumberList(entryForm.strategy_ids, "Selecciona al menos una estrategia aplicada."),
        other_strategy_detail: optionalText(entryForm.other_strategy_detail),
        goal: requiredText(entryForm.goal, "Escribe el objetivo de la estrategia."),
        description: requiredText(entryForm.description, "Describe cómo se aplicó la estrategia."),
        population: requiredRangeNumber(entryForm.population, 0, 10000, "La población debe ser un número válido."),
        obtained_results: optionalText(entryForm.obtained_results),
        support_resource: optionalText(entryForm.support_resource),
        high_result: high,
        medium_result: medium,
        low_result: low,
        evidence: optionalText(entryForm.support_resource),
      });
      if (entryForm.uses_classroom_project) {
        const projectHigh = requiredRangeNumber(projectForm.high_result, 0, 100, "El porcentaje alto del proyecto debe estar entre 0 y 100.");
        const projectMedium = requiredRangeNumber(projectForm.medium_result, 0, 100, "El porcentaje medio del proyecto debe estar entre 0 y 100.");
        const projectLow = requiredRangeNumber(projectForm.low_result, 0, 100, "El porcentaje bajo del proyecto debe estar entre 0 y 100.");
        if (projectHigh + projectMedium + projectLow > 100) {
          throw new Error("La suma de Alto, Medio y Bajo del proyecto de aula no puede superar 100%.");
        }
        const project = await createClassroomProject({
          year: requiredRangeNumber(entryForm.year, 2000, 2100, "Selecciona un año académico válido."),
          period: requiredRangeNumber(entryForm.period, 1, 4, "Selecciona un periodo académico válido."),
          group_id: requiredNumber(entryForm.group_id, "Selecciona el grupo académico."),
          project: requiredText(projectForm.project, "Describe el proyecto de aula."),
          implementation: requiredText(projectForm.implementation, "Describe cómo se implementó el proyecto."),
          high_result: projectHigh,
          medium_result: projectMedium,
          low_result: projectLow,
          evidence: optionalText(projectForm.evidence),
        });
        setLatestProjectIdForEvidence(project.id);
        setProjectForm(buildDefaultProjectForm());
      }
      setLatestRecordIdForEvidence(created.id);
      setEntryForm(buildDefaultEntryForm());
      const nextDashboard = await getPedagogicalDashboard(toDashboardFilters(filters));
      setDashboard(nextDashboard);
      setMessage("Registro pedagógico guardado. Si ya existía una entrega para ese grupo y periodo, quedó actualizada.");
    });
  }

  /**
   * Uploads the selected evidence file to the latest pedagogical record.
   *
   * @param event - Browser form submit event.
   */
  async function handleUploadEvidence(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    await runWork(async () => {
      if (!latestRecordIdForEvidence) {
        throw new Error("Guarda primero el registro pedagógico. Después podrás adjuntar la evidencia aquí.");
      }
      if (!evidenceFile) {
        throw new Error("Selecciona el archivo de evidencia que vas a cargar.");
      }
      assertEvidenceFileSize(evidenceFile);
      const created = await uploadPedagogicalEvidence(latestRecordIdForEvidence, evidenceFile);
      setEvidenceFile(null);
      setMessage(`Evidencia cargada correctamente. ID de evidencia: ${created.id}.`);
      const nextDashboard = await getPedagogicalDashboard(toDashboardFilters(filters));
      setDashboard(nextDashboard);
    });
  }

  /**
   * Uploads the selected evidence file to the latest classroom project.
   *
   * @param event - Browser form submit event.
   */
  async function handleUploadProjectEvidence(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    await runWork(async () => {
      if (!latestProjectIdForEvidence) {
        throw new Error("Guarda primero el proyecto de aula. Después podrás adjuntar la evidencia aquí.");
      }
      if (!projectEvidenceFile) {
        throw new Error("Selecciona el archivo de evidencia del proyecto de aula.");
      }
      assertEvidenceFileSize(projectEvidenceFile);
      const created = await uploadClassroomProjectEvidence(latestProjectIdForEvidence, projectEvidenceFile);
      setProjectEvidenceFile(null);
      setMessage(`Evidencia del proyecto cargada correctamente. ID de evidencia: ${created.id}.`);
      const nextDashboard = await getPedagogicalDashboard(toDashboardFilters(filters));
      setDashboard(nextDashboard);
    });
  }

  /**
   * Downloads the filtered Pedagogical Word report.
   */
  async function handleDownloadReport(): Promise<void> {
    await runWork(async () => {
      const file = await downloadPedagogicalWordReport(toDashboardFilters(filters), includeReportAttachments);
      const url = window.URL.createObjectURL(file.blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = file.filename ?? (includeReportAttachments ? "informe-estrategias-pedagogicas-con-evidencias.zip" : "informe-estrategias-pedagogicas.docx");
      link.click();
      window.URL.revokeObjectURL(url);
      setMessage(includeReportAttachments ? "Reporte ZIP con evidencias generado." : "Reporte Word generado.");
    });
  }

  if (isLoading) {
    return <LoadingPanel />;
  }

  if (!canConsult) {
    return (
      <section className="panel">
        <h2 className="panel-title">Estrategias Pedagógicas y Didácticas</h2>
        <p className="mt-2 text-sm text-[var(--text-muted)]">Tu rol actual no tiene permisos para consultar este módulo.</p>
      </section>
    );
  }

  return (
    <div className="space-y-5">
      <section className="flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="text-sm font-medium text-[var(--text-muted)]">Módulo 3</p>
          <h1 className="mt-1 text-2xl font-semibold tracking-normal">Seguimiento a Estrategias Pedagógicas y Didácticas</h1>
          <p className="mt-2 max-w-3xl text-sm leading-6 text-[var(--text-muted)]">
            Registra estrategias por grupo, consulta el catálogo institucional antes de seleccionar y genera reportes por
            programa o espacio académico.
          </p>
        </div>
        <button className="secondary-button px-4" disabled={isWorking} type="button" onClick={() => void loadInitialData()}>
          <RefreshCw aria-hidden="true" className="h-4 w-4" />
          Actualizar
        </button>
      </section>

      <Feedback
        error={error}
        message={message}
        onDismiss={() => {
          setError(null);
          setMessage(null);
        }}
      />

      <div className="flex flex-wrap gap-2">
        <TabButton active={activeTab === "dashboard"} label="Dashboard" onClick={() => setActiveTab("dashboard")} />
        <TabButton active={activeTab === "catalog"} label="Catálogo" onClick={() => setActiveTab("catalog")} />
        {canCapture ? <TabButton active={activeTab === "capture"} label="Registro" onClick={() => setActiveTab("capture")} /> : null}
        <TabButton active={activeTab === "reports"} label="Reporte" onClick={() => setActiveTab("reports")} />
      </div>

      {activeTab === "dashboard" && filterOptions ? (
        <DashboardSection
          dashboard={dashboard}
          filters={filters}
          isWorking={isWorking}
          options={filterOptions}
          setFilters={setFilters}
          onApplyFilters={handleApplyFilters}
          onResetFilters={handleResetFilters}
        />
      ) : null}

      {activeTab === "capture" && canCapture && filterOptions ? (
        <CaptureSection
          entryForm={entryForm}
          evidenceFile={evidenceFile}
          isWorking={isWorking}
          latestRecordIdForEvidence={latestRecordIdForEvidence}
          latestProjectIdForEvidence={latestProjectIdForEvidence}
          options={filterOptions}
          projectEvidenceFile={projectEvidenceFile}
          projectForm={projectForm}
          strategies={strategies}
          setEntryForm={setEntryForm}
          setEvidenceFile={setEvidenceFile}
          setProjectEvidenceFile={setProjectEvidenceFile}
          setProjectForm={setProjectForm}
          onCreateRecord={handleCreateRecord}
          onUploadEvidence={handleUploadEvidence}
          onUploadProjectEvidence={handleUploadProjectEvidence}
        />
      ) : null}

      {activeTab === "catalog" ? <CatalogSection strategies={strategies} /> : null}

      {activeTab === "reports" && filterOptions ? (
        <ReportsSection
          dashboard={dashboard}
          filters={filters}
          includeAttachments={includeReportAttachments}
          isWorking={isWorking}
          options={filterOptions}
          setFilters={setFilters}
          setIncludeAttachments={setIncludeReportAttachments}
          onApplyFilters={handleApplyFilters}
          onDownloadReport={handleDownloadReport}
          onResetFilters={handleResetFilters}
        />
      ) : null}
    </div>
  );
}

/**
 * Displays pedagogical filters, KPIs, strategy distribution, and recent records.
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
  dashboard: PedagogicalDashboard | null;
  filters: FilterFormState;
  options: PedagogicalFilterOptions;
  isWorking: boolean;
  setFilters: (filters: FilterFormState) => void;
  onApplyFilters: (event: FormEvent<HTMLFormElement>) => void;
  onResetFilters: () => Promise<void>;
}) {
  const maxStrategyCount = Math.max(...(dashboard?.strategy_distribution.map((row) => Number(row.total)) ?? [1]), 1);

  return (
    <div className="grid gap-4 xl:grid-cols-[320px_1fr]">
      <FilterPanel
        filters={filters}
        isWorking={isWorking}
        options={options}
        setFilters={setFilters}
        onReset={onResetFilters}
        onSubmit={onApplyFilters}
      />

      <div className="space-y-4">
        <section className="grid gap-4 md:grid-cols-6">
          <MetricCard label="Registros" value={dashboard?.kpis.records_count ?? 0} />
          <MetricCard label="Grupos" value={dashboard?.kpis.groups_count ?? 0} />
          <MetricCard label="Docentes" value={dashboard?.kpis.teachers_count ?? 0} />
          <MetricCard label="Espacios" value={dashboard?.kpis.subjects_count ?? 0} />
          <MetricCard label="Población" value={dashboard?.kpis.population_count ?? 0} />
          <MetricCard label="Evidencias" value={dashboard?.kpis.evidence_count ?? 0} />
        </section>

        <section className="panel">
          <div className="flex items-center justify-between">
            <h2 className="panel-title">Estrategias más usadas</h2>
            <BarChart3 aria-hidden="true" className="h-4 w-4 text-[var(--brand-accent)]" />
          </div>
          <div className="mt-4 space-y-3">
            {dashboard?.strategy_distribution.length ? (
              dashboard.strategy_distribution.slice(0, 10).map((row) => (
                <div className="space-y-1" key={row.strategy_id}>
                  <div className="flex gap-3 text-sm">
                    <span className="line-clamp-1 font-semibold">{row.strategy_name}</span>
                    <span className="ml-auto font-semibold">{row.total}</span>
                  </div>
                  <div className="h-2 rounded-full bg-[var(--surface-muted)]">
                    <div
                      className="h-2 rounded-full bg-[var(--brand-info)]"
                      style={{ width: `${Math.max((Number(row.total) / maxStrategyCount) * 100, 4)}%` }}
                    />
                  </div>
                </div>
              ))
            ) : (
              <EmptyState text="Aún no hay estrategias para los filtros seleccionados." />
            )}
          </div>
        </section>

        <section className="panel">
          <h2 className="panel-title">Registros recientes por espacio académico</h2>
          <DataTable
            emptyText="No hay registros pedagógicos para los filtros actuales."
            headers={["Periodo", "Programa", "Espacio", "Grupo", "Estrategia", "Población", "Evidencias"]}
            rows={(dashboard?.records ?? []).slice(0, 10).map((record) => [
              `${record.year}-${record.period}`,
              record.program_name,
              record.subject_name,
              record.group_name,
              record.strategy_names || record.strategy_name,
              String(record.population ?? 0),
              String(record.evidence_files_count ?? 0),
            ])}
          />
        </section>

        <section className="panel">
          <h2 className="panel-title">Proyectos de aula recientes</h2>
          <DataTable
            emptyText="No hay proyectos de aula para los filtros actuales."
            headers={["Periodo", "Programa", "Espacio", "Grupo", "Proyecto", "Evidencias"]}
            rows={(dashboard?.classroom_projects ?? []).slice(0, 8).map((project) => [
              `${project.year}-${project.period}`,
              project.program_name,
              project.subject_name,
              project.group_name,
              project.project,
              String(project.evidence_files_count ?? 0),
            ])}
          />
        </section>
      </div>
    </div>
  );
}

/**
 * Renders strategy capture, evidence upload, and classroom project forms.
 */
function CaptureSection({
  entryForm,
  projectForm,
  evidenceFile,
  projectEvidenceFile,
  latestRecordIdForEvidence,
  latestProjectIdForEvidence,
  options,
  strategies,
  isWorking,
  setEntryForm,
  setProjectForm,
  setEvidenceFile,
  setProjectEvidenceFile,
  onCreateRecord,
  onUploadEvidence,
  onUploadProjectEvidence,
}: {
  entryForm: EntryFormState;
  projectForm: ProjectFormState;
  evidenceFile: File | null;
  projectEvidenceFile: File | null;
  latestRecordIdForEvidence: number | null;
  latestProjectIdForEvidence: number | null;
  options: PedagogicalFilterOptions;
  strategies: PedagogicalStrategy[];
  isWorking: boolean;
  setEntryForm: (entryForm: EntryFormState) => void;
  setProjectForm: (projectForm: ProjectFormState) => void;
  setEvidenceFile: (file: File | null) => void;
  setProjectEvidenceFile: (file: File | null) => void;
  onCreateRecord: (event: FormEvent<HTMLFormElement>) => void;
  onUploadEvidence: (event: FormEvent<HTMLFormElement>) => void;
  onUploadProjectEvidence: (event: FormEvent<HTMLFormElement>) => void;
}) {
  const contextGroupId = entryForm.group_id || projectForm.group_id;
  const contextYear = entryForm.year || projectForm.year;
  const contextPeriod = entryForm.period || projectForm.period;
  const selectedGroup = options.groups.find((group) => String(group.id) === contextGroupId);
  const selectedStrategies = strategies.filter((strategy) => entryForm.strategy_ids.includes(String(strategy.id)));
  const requiresCustomDetail = selectedStrategies.some((strategy) => strategy.requires_custom_detail);
  const showProjectEvidenceUpload = entryForm.uses_classroom_project || latestProjectIdForEvidence !== null;
  const totalResult =
    (toOptionalNumber(entryForm.high_result) ?? 0) +
    (toOptionalNumber(entryForm.medium_result) ?? 0) +
    (toOptionalNumber(entryForm.low_result) ?? 0);

  /**
   * Updates shared capture context in both forms.
   *
   * @param patch - Shared context fields to apply.
   */
  function updateContext(patch: Pick<EntryFormState, "year" | "period" | "group_id">): void {
    setEntryForm({ ...entryForm, ...patch });
    setProjectForm({ ...projectForm, ...patch });
  }

  /**
   * Updates the shared group and copies its academic period when available.
   *
   * @param value - Selected group identifier.
   */
  function handleContextGroupChange(value: string): void {
    const group = options.groups.find((item) => String(item.id) === value);
    updateContext({
      group_id: value,
      year: group?.year ? String(group.year) : contextYear,
      period: group?.period ? String(group.period) : contextPeriod,
    });
  }

  return (
    <div className="space-y-4">
      <section className="panel">
        <h2 className="panel-title">Contexto de captura</h2>
        <p className="mt-2 text-sm leading-6 text-[var(--text-muted)]">
          Esta selección se aplica al registro de estrategia, proyecto de aula y sus evidencias.
        </p>
        <div className="mt-5 grid gap-4 md:grid-cols-3">
          <OptionSelect
            label="Grupo"
            options={options.groups}
            placeholder="Selecciona el grupo de trabajo"
            required
            value={contextGroupId}
            onChange={handleContextGroupChange}
          />
          <FormSelect
            label="Año académico"
            options={buildYearSelectOptions(options)}
            required
            value={contextYear}
            onChange={(value) => updateContext({ year: value, period: contextPeriod, group_id: contextGroupId })}
          />
          <FormSelect
            label="Periodo"
            options={buildPeriodSelectOptions(options)}
            required
            value={contextPeriod}
            onChange={(value) => updateContext({ year: contextYear, period: value, group_id: contextGroupId })}
          />
        </div>
        <div className="mt-4 grid gap-4 md:grid-cols-3">
          <ReadonlyField label="Programa" value={selectedGroup?.program_name ?? "Se define al seleccionar grupo"} />
          <ReadonlyField label="Espacio académico" value={selectedGroup?.subject_name ?? "Se define al seleccionar grupo"} />
          <ReadonlyField label="Docente del grupo" value={selectedGroup?.teacher_name ?? "Se define al seleccionar grupo"} />
        </div>
      </section>

      <div className="grid gap-4 xl:grid-cols-[1fr_400px]">
        <section className="panel">
          <h2 className="panel-title">Registrar estrategia aplicada</h2>
          <p className="mt-2 text-sm leading-6 text-[var(--text-muted)]">
            Diligencia un registro por grupo cuando se haya aplicado una estrategia pedagógica o didáctica en el espacio
            académico.
          </p>
          <form className="mt-5 grid gap-4" onSubmit={onCreateRecord}>
            <CheckboxGroup
              label="Estrategias aplicadas"
              options={strategies.map((strategy) => ({ id: strategy.id, name: strategy.name }))}
              values={entryForm.strategy_ids}
              onChange={(values) => setEntryForm({ ...entryForm, strategy_ids: values })}
            />

            {selectedStrategies.length ? (
              <details className="rounded-md border border-[var(--border-soft)] bg-[var(--surface-muted)] px-4 py-3">
                <summary className="cursor-pointer text-sm font-semibold text-[var(--text-primary)]">
                  {selectedStrategies.length} estrategia(s) seleccionada(s): {selectedStrategies.map((strategy) => strategy.name).join(", ")}
                </summary>
                <div className="mt-3 grid gap-3">
                  {selectedStrategies.map((strategy) => <StrategyDetail key={strategy.id} strategy={strategy} compact />)}
                </div>
              </details>
            ) : null}

            {requiresCustomDetail ? (
              <FormTextarea
                label="Detalle de otra estrategia"
                placeholder="Explica cuál fue la estrategia, por qué no aparece en el catálogo y cómo se alinea con la intención formativa."
                required
                value={entryForm.other_strategy_detail}
                onChange={(value) => setEntryForm({ ...entryForm, other_strategy_detail: value })}
              />
            ) : null}

            <FormTextarea
              label="Objetivo"
              placeholder="Ejemplo: fortalecer la resolución de problemas mediante análisis de casos del contexto profesional."
              required
              value={entryForm.goal}
              onChange={(value) => setEntryForm({ ...entryForm, goal: value })}
            />
            <FormTextarea
              label="Descripción"
              placeholder="Describe cómo se aplicó la estrategia, fases, actividades, productos, rol del docente y rol de estudiantes."
              required
              value={entryForm.description}
              onChange={(value) => setEntryForm({ ...entryForm, description: value })}
            />
            <div className="grid gap-4 md:grid-cols-[180px_1fr]">
              <FormInput
                label="Población"
                min="0"
                placeholder="Ejemplo: 28"
                required
                type="number"
                value={entryForm.population}
                onChange={(value) => setEntryForm({ ...entryForm, population: value })}
              />
              <FormTextarea
                label="Resultados obtenidos"
                placeholder="Resume aprendizajes, productos, participación, logros o evidencias de mejora observadas."
                value={entryForm.obtained_results}
                onChange={(value) => setEntryForm({ ...entryForm, obtained_results: value })}
              />
            </div>
            <FormTextarea
              label="Recurso de apoyo"
              placeholder="Pega enlace, nombre de archivo, guía, rúbrica, evidencia LMS, acta o material usado."
              value={entryForm.support_resource}
              onChange={(value) => setEntryForm({ ...entryForm, support_resource: value })}
            />

            <div>
              <div className="grid gap-4 md:grid-cols-3">
                <FormInput label="% Alto" max="100" min="0" placeholder="Ejemplo: 45" required type="number" value={entryForm.high_result} onChange={(value) => setEntryForm({ ...entryForm, high_result: value })} />
                <FormInput label="% Medio" max="100" min="0" placeholder="Ejemplo: 40" required type="number" value={entryForm.medium_result} onChange={(value) => setEntryForm({ ...entryForm, medium_result: value })} />
                <FormInput label="% Bajo" max="100" min="0" placeholder="Ejemplo: 15" required type="number" value={entryForm.low_result} onChange={(value) => setEntryForm({ ...entryForm, low_result: value })} />
              </div>
              <p className={`mt-2 text-xs ${totalResult > 100 ? "text-red-600" : "text-[var(--text-muted)]"}`}>
                Total reportado: {totalResult}%. La suma no debe superar 100%.
              </p>
            </div>

            <label className="flex items-start gap-3 rounded-md border border-[var(--border-soft)] bg-[var(--surface-muted)] px-3 py-3 text-sm">
              <input
                checked={entryForm.uses_classroom_project}
                className="mt-1 h-4 w-4 accent-[var(--brand-accent)]"
                type="checkbox"
                onChange={(event) => setEntryForm({ ...entryForm, uses_classroom_project: event.target.checked })}
              />
              <span>
                <span className="block font-semibold text-[var(--text-primary)]">Se usó proyecto de aula</span>
                <span className="text-[var(--text-muted)]">
                  Marca esta opción solo si la estrategia incluyó un proyecto de aula; en ese caso se solicitará su información.
                </span>
              </span>
            </label>

            {entryForm.uses_classroom_project ? (
              <div className="grid gap-4 rounded-md border border-[var(--border-soft)] bg-[var(--surface-muted)] p-4">
                <FormTextarea label="Proyecto" placeholder="Nombre o descripción corta del proyecto de aula." required value={projectForm.project} onChange={(value) => setProjectForm({ ...projectForm, project: value })} />
                <FormTextarea label="Implementación" placeholder="Describe cómo se desarrolló el proyecto, entregables y evidencias." required value={projectForm.implementation} onChange={(value) => setProjectForm({ ...projectForm, implementation: value })} />
                <div className="grid gap-3 md:grid-cols-3">
                  <FormInput label="% Alto proyecto" max="100" min="0" placeholder="40" required type="number" value={projectForm.high_result} onChange={(value) => setProjectForm({ ...projectForm, high_result: value })} />
                  <FormInput label="% Medio proyecto" max="100" min="0" placeholder="45" required type="number" value={projectForm.medium_result} onChange={(value) => setProjectForm({ ...projectForm, medium_result: value })} />
                  <FormInput label="% Bajo proyecto" max="100" min="0" placeholder="15" required type="number" value={projectForm.low_result} onChange={(value) => setProjectForm({ ...projectForm, low_result: value })} />
                </div>
                <FormTextarea label="Evidencia o recurso del proyecto" placeholder="Enlace, acta, presentación o producto entregado. Si tienes archivo, guárdalo primero y luego súbelo en el bloque de evidencia del proyecto." value={projectForm.evidence} onChange={(value) => setProjectForm({ ...projectForm, evidence: value })} />
              </div>
            ) : null}

            <button className="primary-button w-full md:w-fit md:px-5" disabled={isWorking} type="submit">
              {isWorking ? <Loader2 aria-hidden="true" className="h-5 w-5 animate-spin" /> : <Save aria-hidden="true" className="h-5 w-5" />}
              Guardar estrategia
            </button>
          </form>
        </section>

        <section className="space-y-4">
          <div className="panel">
            <h2 className="panel-title">Cargar evidencia</h2>
            <p className="mt-2 text-sm leading-6 text-[var(--text-muted)]">
              Primero guarda la estrategia. Luego adjunta aquí la evidencia para ese registro.
            </p>
            <div
              className={`mt-4 rounded-md border px-3 py-2 text-sm ${
                latestRecordIdForEvidence
                  ? "border-emerald-300 bg-emerald-50 text-emerald-900 dark:border-emerald-900/60 dark:bg-emerald-950/40 dark:text-emerald-100"
                  : "border-amber-300 bg-amber-50 text-amber-900 dark:border-amber-900/60 dark:bg-amber-950/40 dark:text-amber-100"
              }`}
            >
              {latestRecordIdForEvidence
                ? "Registro guardado. La evidencia se asociará automáticamente al registro vigente."
                : "Guarda primero la estrategia para habilitar la carga de evidencia."}
            </div>
            <form className="mt-5 grid gap-4" onSubmit={onUploadEvidence}>
              <FileInput
                file={evidenceFile}
                helpText="El archivo se guardará asociado al registro pedagógico vigente."
                onChange={setEvidenceFile}
              />
              <button className="secondary-button w-full" disabled={isWorking || !latestRecordIdForEvidence} type="submit">
                <UploadCloud aria-hidden="true" className="h-5 w-5" />
                Subir evidencia
              </button>
            </form>
          </div>

          {showProjectEvidenceUpload ? (
            <div className="panel">
              <h2 className="panel-title">Evidencia del proyecto de aula</h2>
              <p className="mt-2 text-sm leading-6 text-[var(--text-muted)]">
                Este bloque se habilita cuando marcas y guardas un registro que incluya proyecto de aula.
              </p>
              {latestProjectIdForEvidence ? (
                <p className="mt-4 rounded-md border border-emerald-300 bg-emerald-50 px-3 py-2 text-sm text-emerald-900 dark:border-emerald-900/60 dark:bg-emerald-950/40 dark:text-emerald-100">
                  Proyecto guardado. La evidencia se asociará automáticamente al proyecto de aula vigente.
                </p>
              ) : (
                <p className="mt-4 rounded-md border border-amber-300 bg-amber-50 px-3 py-2 text-sm text-amber-900 dark:border-amber-900/60 dark:bg-amber-950/40 dark:text-amber-100">
                  Guarda primero el registro con proyecto de aula para habilitar esta carga.
                </p>
              )}
              <form className="mt-5 grid gap-4 border-t border-[var(--border-soft)] pt-5" onSubmit={onUploadProjectEvidence}>
                <FileInput
                  file={projectEvidenceFile}
                  helpText="El archivo se guardará asociado al proyecto de aula vigente."
                  onChange={setProjectEvidenceFile}
                />
                <button className="secondary-button w-full" disabled={isWorking || !latestProjectIdForEvidence} type="submit">
                  <UploadCloud aria-hidden="true" className="h-5 w-5" />
                  Subir evidencia del proyecto
                </button>
              </form>
            </div>
          ) : null}
        </section>
      </div>
    </div>
  );
}

/**
 * Displays the strategy catalog with institutional detail.
 */
function CatalogSection({ strategies }: { strategies: PedagogicalStrategy[] }) {
  const [selectedStrategyId, setSelectedStrategyId] = useState(strategies[0]?.id ? String(strategies[0].id) : "");
  const selectedStrategy = strategies.find((strategy) => String(strategy.id) === selectedStrategyId) ?? strategies[0];

  return (
    <div className="grid gap-4 xl:grid-cols-[360px_1fr]">
      <section className="panel h-fit">
        <h2 className="panel-title">Listado de estrategias</h2>
        <div className="mt-4 space-y-2">
          {strategies.map((strategy) => (
            <button
              className={`w-full rounded-md border px-3 py-3 text-left text-sm font-semibold transition ${
                String(strategy.id) === String(selectedStrategy?.id)
                  ? "border-[var(--brand-info)] bg-[color-mix(in_srgb,var(--brand-info)_12%,transparent)] text-[var(--brand-info)]"
                  : "border-[var(--border-soft)] bg-[var(--surface)] text-[var(--text-primary)] hover:bg-[var(--surface-muted)]"
              }`}
              key={strategy.id}
              type="button"
              onClick={() => setSelectedStrategyId(String(strategy.id))}
            >
              {strategy.name}
            </button>
          ))}
        </div>
      </section>
      <section className="panel">{selectedStrategy ? <StrategyDetail strategy={selectedStrategy} /> : <EmptyState text="No hay estrategias activas." />}</section>
    </div>
  );
}

/**
 * Renders report filters, context summary, and Word download action.
 */
function ReportsSection({
  dashboard,
  filters,
  includeAttachments,
  options,
  isWorking,
  setFilters,
  setIncludeAttachments,
  onApplyFilters,
  onResetFilters,
  onDownloadReport,
}: {
  dashboard: PedagogicalDashboard | null;
  filters: FilterFormState;
  includeAttachments: boolean;
  options: PedagogicalFilterOptions;
  isWorking: boolean;
  setFilters: (filters: FilterFormState) => void;
  setIncludeAttachments: (value: boolean) => void;
  onApplyFilters: (event: FormEvent<HTMLFormElement>) => void;
  onResetFilters: () => Promise<void>;
  onDownloadReport: () => Promise<void>;
}) {
  return (
    <div className="grid gap-4 xl:grid-cols-[320px_1fr]">
      <FilterPanel filters={filters} isWorking={isWorking} options={options} setFilters={setFilters} onReset={onResetFilters} onSubmit={onApplyFilters} />
      <section className="panel">
        <div className="flex flex-col gap-4 md:flex-row md:items-start md:justify-between">
          <div>
            <h2 className="panel-title">Reporte Word institucional</h2>
            <p className="mt-2 max-w-2xl text-sm leading-6 text-[var(--text-muted)]">
              Genera el informe por programa o espacio académico con las estrategias aplicadas, resultados, población y
              evidencias registradas. El Word siempre relaciona las evidencias entregadas; si marcas adjuntos se
              descargará un ZIP con los archivos disponibles.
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
                <span className="text-[var(--text-muted)]">Incluye el Word, manifiesto y evidencias físicas disponibles.</span>
              </span>
            </label>
          </div>
          <button className="primary-button px-5" disabled={isWorking} type="button" onClick={() => void onDownloadReport()}>
            {isWorking ? <Loader2 aria-hidden="true" className="h-5 w-5 animate-spin" /> : <Download aria-hidden="true" className="h-5 w-5" />}
            {includeAttachments ? "Descargar ZIP" : "Descargar Word"}
          </button>
        </div>
        <div className="mt-6 grid gap-4 md:grid-cols-4">
          <MetricCard label="Registros" value={dashboard?.kpis.records_count ?? 0} />
          <MetricCard label="Espacios" value={dashboard?.kpis.subjects_count ?? 0} />
          <MetricCard label="Población" value={dashboard?.kpis.population_count ?? 0} />
          <MetricCard label="Proyectos de aula" value={dashboard?.classroom_projects.length ?? 0} />
        </div>
        <div className="mt-6">
          <DataTable
            emptyText="Aplica filtros o registra información para previsualizar lo que irá al informe."
            headers={["Semestre", "Espacio académico", "Estrategia", "Objetivo", "Resultados"]}
            rows={(dashboard?.records ?? []).slice(0, 8).map((record) => [
              String(record.semester ?? ""),
              record.subject_name,
              record.strategy_names || record.strategy_name,
              record.goal,
              record.obtained_results || resultText(record.high_result, record.medium_result, record.low_result),
            ])}
          />
        </div>
        <div className="mt-6">
          <DataTable
            emptyText="No hay proyectos de aula para los filtros seleccionados."
            headers={["Semestre", "Espacio académico", "Proyecto de aula", "Implementación", "Evidencias"]}
            rows={(dashboard?.classroom_projects ?? []).slice(0, 8).map((project) => [
              String(project.semester ?? ""),
              project.subject_name,
              project.project,
              project.implementation,
              String(project.evidence_files_count ?? 0),
            ])}
          />
        </div>
      </section>
    </div>
  );
}

/**
 * Renders the reusable pedagogical filter form.
 */
function FilterPanel({
  filters,
  options,
  isWorking,
  setFilters,
  onSubmit,
  onReset,
}: {
  filters: FilterFormState;
  options: PedagogicalFilterOptions;
  isWorking: boolean;
  setFilters: (filters: FilterFormState) => void;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
  onReset: () => Promise<void>;
}) {
  const scopedGroups = getScopedGroupOptions(options.groups, filters);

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
      <div className="flex items-center justify-between">
        <h2 className="panel-title">Filtros</h2>
        <ClipboardList aria-hidden="true" className="h-4 w-4 text-[var(--brand-accent)]" />
      </div>
      <FormSelect label="Año" options={[{ value: "", label: "Todos los años" }, ...buildYearSelectOptions(options)]} required={false} value={filters.year} onChange={(value) => updateFilter("year", value)} />
      <FormSelect label="Periodo" options={[{ value: "", label: "Todos los periodos" }, ...buildPeriodSelectOptions(options)]} required={false} value={filters.period} onChange={(value) => updateFilter("period", value)} />
      <OptionSelect label="Programa" options={options.programs} placeholder="Todos los programas" required={false} value={filters.program_id} onChange={(value) => updateFilter("program_id", value)} />
      <OptionSelect label="Espacio académico" options={options.subjects} placeholder="Todos los espacios" required={false} value={filters.subject_id} onChange={(value) => updateFilter("subject_id", value)} />
      <OptionSelect label="Grupo" options={scopedGroups} placeholder="Todos los grupos" required={false} value={filters.group_id} onChange={(value) => updateFilter("group_id", value)} />
      <OptionSelect label="Docente" options={options.teachers} placeholder="Todos los docentes" required={false} value={filters.teacher_id} onChange={(value) => updateFilter("teacher_id", value)} />
      <OptionSelect label="Estrategia" options={options.strategies} placeholder="Todas las estrategias" required={false} value={filters.strategy_id} onChange={(value) => updateFilter("strategy_id", value)} />
      <div className="grid grid-cols-2 gap-2 pt-2">
        <button className="primary-button" disabled={isWorking} type="submit">Aplicar</button>
        <button className="secondary-button" disabled={isWorking} type="button" onClick={() => void onReset()}>
          <RotateCcw aria-hidden="true" className="h-4 w-4" />
          Limpiar
        </button>
      </div>
    </form>
  );
}

/**
 * Renders strategy details for review before selection.
 */
function StrategyDetail({ strategy, compact = false }: { strategy: PedagogicalStrategy; compact?: boolean }) {
  return (
    <div className={`rounded-md border border-[var(--border-soft)] bg-[var(--surface-muted)] ${compact ? "p-4" : "p-5"}`}>
      <div className="flex items-start gap-3">
        <BookOpenText aria-hidden="true" className="mt-1 h-5 w-5 text-[var(--brand-accent)]" />
        <div>
          <h3 className="text-sm font-bold">{strategy.name}</h3>
          {strategy.requires_custom_detail ? <span className="status-pill mt-2">Requiere detalle</span> : null}
        </div>
      </div>
      <div className="mt-4 grid gap-4 text-sm leading-6 text-[var(--text-muted)]">
        <p>{strategy.description}</p>
        {strategy.theoretical_basis ? (
          <div>
            <p className="font-semibold text-[var(--text-primary)]">Fundamento</p>
            <p>{strategy.theoretical_basis}</p>
          </div>
        ) : null}
        {strategy.typical_evidence ? (
          <div>
            <p className="font-semibold text-[var(--text-primary)]">Evidencias sugeridas</p>
            <p>{strategy.typical_evidence}</p>
          </div>
        ) : null}
      </div>
    </div>
  );
}

/**
 * Renders an evidence file input with selected file feedback.
 */
function FileInput({
  file,
  helpText,
  required = true,
  onChange,
}: {
  file: File | null;
  helpText: string;
  required?: boolean;
  onChange: (file: File | null) => void;
}) {
  return (
    <label className="block">
      <FieldLabel label="Archivo de evidencia" required={required} />
      <div className="grid min-h-32 rounded-md border border-dashed border-[var(--border-strong)] bg-[var(--surface-muted)] px-4 py-5 text-left">
        <FileUp aria-hidden="true" className="h-8 w-8 text-[var(--brand-accent)]" />
        <p className="mt-2 text-sm font-semibold">{file ? file.name : "Selecciona PDF, imagen, Word, Excel u otro soporte"}</p>
        <p className="mt-1 text-xs text-[var(--text-muted)]">{helpText} {EVIDENCE_FILE_SIZE_HELP_TEXT}</p>
        <input className="mt-4 block w-full text-sm text-[var(--text-muted)]" required={required} type="file" onChange={(event) => onChange(event.target.files?.[0] ?? null)} />
      </div>
    </label>
  );
}

/**
 * Displays one dashboard metric.
 */
function MetricCard({ label, value }: { label: string; value: number | string }) {
  return (
    <article className="panel">
      <p className="text-sm font-medium text-[var(--text-muted)]">{label}</p>
      <p className="mt-3 break-words text-2xl font-semibold">{value}</p>
    </article>
  );
}

/**
 * Renders a compact data table.
 */
function DataTable({ headers, rows, emptyText }: { headers: string[]; rows: string[][]; emptyText: string }) {
  if (!rows.length) {
    return <EmptyState text={emptyText} />;
  }
  return (
    <div className="mt-4 overflow-x-auto">
      <table className="min-w-full border-separate border-spacing-0 text-left text-sm">
        <thead>
          <tr>{headers.map((header) => <th className="border-b border-[var(--border-soft)] px-3 py-3 font-bold text-[var(--text-muted)]" key={header}>{header}</th>)}</tr>
        </thead>
        <tbody>
          {rows.map((row, rowIndex) => (
            <tr key={`${row.join("-")}-${rowIndex}`}>
              {row.map((cell, cellIndex) => (
                <td className="max-w-72 border-b border-[var(--border-soft)] px-3 py-3 align-top text-[var(--text-primary)]" key={`${cell}-${cellIndex}`}>
                  <span className="line-clamp-3">{cell}</span>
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
 * Displays a tab button.
 */
function TabButton({ active, label, onClick }: { active: boolean; label: string; onClick: () => void }) {
  return (
    <button className={`tab-button ${active ? "tab-button-active" : ""}`} type="button" onClick={onClick}>{label}</button>
  );
}

/**
 * Renders a text or numeric input with label and validation mark.
 */
function FormInput({ label, value, onChange, placeholder, required = true, type = "text", min, max }: { label: string; value: string; onChange: (value: string) => void; placeholder: string; required?: boolean; type?: string; min?: string; max?: string }) {
  return (
    <label className="block">
      <FieldLabel label={label} required={required} />
      <input className="form-input" max={max} min={min} placeholder={placeholder} required={required} type={type} value={value} onChange={(event) => onChange(event.target.value)} />
    </label>
  );
}

/**
 * Renders a textarea with label and validation mark.
 */
function FormTextarea({ label, value, onChange, placeholder, required = false }: { label: string; value: string; onChange: (value: string) => void; placeholder: string; required?: boolean }) {
  return (
    <label className="block">
      <FieldLabel label={label} required={required} />
      <textarea className="form-input min-h-28 resize-y" placeholder={placeholder} required={required} value={value} onChange={(event) => onChange(event.target.value)} />
    </label>
  );
}

/**
 * Renders a native select field.
 */
function FormSelect({ label, value, onChange, options, required = true }: { label: string; value: string; onChange: (value: string) => void; options: Array<{ value: string; label: string }>; required?: boolean }) {
  return (
    <label className="block">
      <FieldLabel label={label} required={required} />
      <select className="form-input form-select" required={required} value={value} onChange={(event) => onChange(event.target.value)}>
        {options.map((option) => <option key={`${option.value}-${option.label}`} value={option.value}>{option.label}</option>)}
      </select>
    </label>
  );
}

/**
 * Renders a select field backed by backend option rows.
 */
function OptionSelect({ label, options, value, onChange, placeholder, required = true }: { label: string; options: PedagogicalFilterOption[]; value: string; onChange: (value: string) => void; placeholder: string; required?: boolean }) {
  return (
    <FormSelect
      label={label}
      options={[{ value: "", label: placeholder }, ...options.map((option) => ({ value: String(option.id), label: formatOptionLabel(option) }))]}
      required={required}
      value={value}
      onChange={onChange}
    />
  );
}

/**
 * Renders a read-only display field.
 */
function ReadonlyField({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <FieldLabel label={label} required={false} />
      <div className="form-input flex items-center text-sm text-[var(--text-muted)]">{value}</div>
    </div>
  );
}

/**
 * Renders a multi-select checkbox group for strategies used in one record.
 */
function CheckboxGroup({
  label,
  options,
  values,
  onChange,
}: {
  label: string;
  options: Array<{ id: number; name: string }>;
  values: string[];
  onChange: (values: string[]) => void;
}) {
  function toggleValue(value: string, checked: boolean): void {
    const nextValues = checked ? [...new Set([...values, value])] : values.filter((item) => item !== value);
    onChange(nextValues);
  }

  return (
    <fieldset>
      <FieldLabel label={label} required />
      <div className="mt-2 grid gap-2 sm:grid-cols-2">
        {options.map((option) => {
          const value = String(option.id);
          return (
            <label className="option-choice" key={option.id}>
              <input
                checked={values.includes(value)}
                type="checkbox"
                value={value}
                onChange={(event) => toggleValue(value, event.target.checked)}
              />
              <span>{option.name}</span>
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}

/**
 * Renders a form label and optional required mark.
 */
function FieldLabel({ label, required }: { label: string; required?: boolean }) {
  return <span className="form-label">{label}{required ? <span className="required-mark"> *</span> : null}</span>;
}

/**
 * Renders dismissible feedback messages.
 */
function Feedback({ error, message, onDismiss }: { error: string | null; message: string | null; onDismiss: () => void }) {
  if (!error && !message) {
    return null;
  }
  return (
    <div className={`flex items-start justify-between gap-3 rounded-md border px-4 py-3 text-sm ${error ? "border-red-300 bg-red-50 text-red-900 dark:border-red-900/60 dark:bg-red-950/40 dark:text-red-100" : "border-emerald-300 bg-emerald-50 text-emerald-900 dark:border-emerald-900/60 dark:bg-emerald-950/40 dark:text-emerald-100"}`}>
      <span>{error ?? message}</span>
      <button className="rounded p-1 hover:bg-black/10" type="button" aria-label="Cerrar mensaje" onClick={onDismiss}>
        <X aria-hidden="true" className="h-4 w-4" />
      </button>
    </div>
  );
}

/**
 * Renders an empty state message.
 */
function EmptyState({ text }: { text: string }) {
  return (
    <div className="mt-4 rounded-md border border-dashed border-[var(--border-strong)] bg-[var(--surface-muted)] px-4 py-8 text-left text-sm text-[var(--text-muted)]">
      {text}
    </div>
  );
}

/**
 * Renders the loading panel for initial module requests.
 */
function LoadingPanel() {
  return (
    <section className="panel grid h-64 place-items-center">
      <div className="text-center">
        <Loader2 aria-hidden="true" className="mx-auto h-8 w-8 animate-spin text-[var(--brand-accent)]" />
        <p className="mt-3 text-sm font-semibold">Cargando Estrategias Pedagógicas</p>
      </div>
    </section>
  );
}

/**
 * Converts filter form state into backend query filters.
 */
function toDashboardFilters(filters: FilterFormState): PedagogicalDashboardFilters {
  return {
    year: toOptionalNumber(filters.year),
    period: toOptionalNumber(filters.period),
    headquarter_id: toOptionalNumber(filters.headquarter_id),
    division_id: toOptionalNumber(filters.division_id),
    faculty_id: toOptionalNumber(filters.faculty_id),
    formation_level_id: toOptionalNumber(filters.formation_level_id),
    program_id: toOptionalNumber(filters.program_id),
    semester: toOptionalNumber(filters.semester),
    subject_id: toOptionalNumber(filters.subject_id),
    group_id: toOptionalNumber(filters.group_id),
    teacher_id: toOptionalNumber(filters.teacher_id),
    strategy_id: toOptionalNumber(filters.strategy_id),
  };
}

function getScopedGroupOptions(groups: PedagogicalFilterOption[], filters: FilterFormState): PedagogicalFilterOption[] {
  return groups.filter((group) => {
    if (filters.program_id && String(group.program_id ?? "") !== filters.program_id) {
      return false;
    }
    if (filters.subject_id && String(group.subject_id ?? "") !== filters.subject_id) {
      return false;
    }
    return true;
  });
}

/**
 * Builds selectable academic years from existing group data.
 */
function buildYearSelectOptions(options: PedagogicalFilterOptions): Array<{ value: string; label: string }> {
  const currentYear = new Date().getFullYear();
  const years = new Set<number>();
  for (const group of options.groups) {
    if (group.year) {
      years.add(group.year);
    }
  }
  for (let year = currentYear - 2; year <= currentYear + 4; year += 1) {
    years.add(year);
  }
  return Array.from(years).sort((a, b) => b - a).map((year) => ({ value: String(year), label: String(year) }));
}

/**
 * Builds selectable academic periods.
 */
function buildPeriodSelectOptions(options: PedagogicalFilterOptions): Array<{ value: string; label: string }> {
  const periods = new Set<number>([1, 2]);
  for (const group of options.groups) {
    if (group.period) {
      periods.add(group.period);
    }
  }
  return Array.from(periods).sort((a, b) => a - b).map((period) => ({ value: String(period), label: `Periodo ${period}` }));
}

/**
 * Formats a backend option according to the metadata it contains.
 */
function formatOptionLabel(option: PedagogicalFilterOption): string {
  if (option.subject_name && option.program_name && option.teacher_name) {
    return `${option.subject_name} · Grupo ${option.name} · ${option.program_name} · ${option.year ?? ""}-${option.period ?? ""} · ${option.teacher_name}`;
  }
  if (option.semester) {
    return `${option.name} · Semestre ${option.semester}`;
  }
  return option.name;
}

/**
 * Parses an optional numeric form value.
 */
function toOptionalNumber(value: string): number | undefined {
  return value === "" ? undefined : Number(value);
}

/**
 * Validates that a required numeric value is present.
 */
function requiredNumber(value: string, message: string): number {
  const number = Number(value);
  if (!value || Number.isNaN(number)) {
    throw new Error(message);
  }
  return number;
}

function requiredNumberList(values: string[], message: string): number[] {
  const parsedValues = values.map((value) => Number(value)).filter((value) => Number.isFinite(value) && value > 0);
  if (!parsedValues.length) {
    throw new Error(message);
  }
  return Array.from(new Set(parsedValues));
}

/**
 * Validates that a required numeric value is within a range.
 */
function requiredRangeNumber(value: string, min: number, max: number, message: string): number {
  const number = requiredNumber(value, message);
  if (number < min || number > max) {
    throw new Error(message);
  }
  return number;
}

/**
 * Validates that a required text value is not empty.
 */
function requiredText(value: string, message: string): string {
  const text = value.trim();
  if (!text) {
    throw new Error(message);
  }
  return text;
}

/**
 * Converts empty form text into null for optional backend fields.
 */
function optionalText(value: string): string | null {
  const text = value.trim();
  return text ? text : null;
}

/**
 * Formats high, medium, and low values into one result text.
 */
function resultText(high: number, medium: number, low: number): string {
  return `Alto ${high}%, Medio ${medium}%, Bajo ${low}%`;
}

/**
 * Returns a readable message from an unknown thrown value.
 */
function getMessage(error: unknown): string {
  if (error instanceof Error) {
    const friendlyMessages: Record<string, string> = {
      "Other strategy detail is required for this strategy.": "Describe cuál fue la estrategia usada cuando seleccionas Otra estrategia.",
      "Result percentages must be between 0 and 100.": "Los porcentajes deben estar entre 0 y 100.",
      "Result percentages cannot add up to more than 100.": "La suma de Alto, Medio y Bajo no puede superar 100%.",
      "Population cannot be negative.": "La población no puede ser negativa.",
      "The teacher is not assigned to this group.": "El docente no está asignado a este grupo.",
    };
    return friendlyMessages[error.message] ?? error.message;
  }
  return "No fue posible completar la acción. Intenta nuevamente.";
}
