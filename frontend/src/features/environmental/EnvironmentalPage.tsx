import {
  BarChart3,
  Download,
  FileUp,
  Leaf,
  Loader2,
  RefreshCw,
  RotateCcw,
  Save,
  UploadCloud,
  X,
} from "lucide-react";
import { FormEvent, useEffect, useMemo, useState } from "react";

import {
  createEnvironmentalRecord,
  downloadEnvironmentalWordReport,
  getEnvironmentalDashboard,
  getEnvironmentalFilters,
  uploadEnvironmentalEvidence,
} from "./environmental-api";
import { EVIDENCE_FILE_SIZE_HELP_TEXT, assertEvidenceFileSize } from "../../lib/evidence";
import { buildNormalizedRoleSet, getNormalizedUserRoles, roleSetIntersects } from "../../lib/roles";
import type { AuthSession } from "../../types/auth";
import type {
  EnvironmentalDashboard,
  EnvironmentalDashboardFilters,
  EnvironmentalFilterOption,
  EnvironmentalFilterOptions,
} from "../../types/environmental";

type EnvironmentalPageProps = {
  session: AuthSession;
};

type EnvironmentalTab = "dashboard" | "capture" | "reports";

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
  sdg_id: string;
};

type EntryFormState = {
  year: string;
  period: string;
  group_id: string;
  strategy: string;
  sdg_ids: string[];
  description: string;
  obtained_results: string;
  support_resource: string;
  high_result: string;
  medium_result: string;
  low_result: string;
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
  sdg_id: "",
};

/**
 * Builds the empty environmental entry form using the current academic year.
 *
 * @returns Empty entry form state.
 */
function buildDefaultEntryForm(): EntryFormState {
  return {
    year: String(new Date().getFullYear()),
    period: "1",
    group_id: "",
    strategy: "",
    sdg_ids: [],
    description: "",
    obtained_results: "",
    support_resource: "",
    high_result: "",
    medium_result: "",
    low_result: "",
  };
}

/**
 * Renders the functional Environmental Dimension follow-up module.
 *
 * @param props - Current authenticated session.
 */
export function EnvironmentalPage({ session }: EnvironmentalPageProps) {
  const [activeTab, setActiveTab] = useState<EnvironmentalTab>("dashboard");
  const [filters, setFilters] = useState<FilterFormState>(defaultFilters);
  const [filterOptions, setFilterOptions] = useState<EnvironmentalFilterOptions | null>(null);
  const [dashboard, setDashboard] = useState<EnvironmentalDashboard | null>(null);
  const [entryForm, setEntryForm] = useState<EntryFormState>(() => buildDefaultEntryForm());
  const [latestRecordIdForEvidence, setLatestRecordIdForEvidence] = useState<number | null>(null);
  const [evidenceFile, setEvidenceFile] = useState<File | null>(null);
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
     * Loads initial environmental dashboard data for the authenticated scope.
     */
    async function loadInitialModuleData(): Promise<void> {
      setIsLoading(true);
      setError(null);
      if (!canConsult) {
        setIsLoading(false);
        return;
      }
      try {
        const [nextFilterOptions, nextDashboard] = await Promise.all([
          getEnvironmentalFilters(),
          getEnvironmentalDashboard(toDashboardFilters(defaultFilters)),
        ]);
        if (!isMounted) {
          return;
        }
        setFilterOptions(nextFilterOptions);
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
   * Reloads filters and dashboard data using the current filter state.
   */
  async function loadInitialData(): Promise<void> {
    setIsLoading(true);
    setError(null);
    try {
      const [nextFilterOptions, nextDashboard] = await Promise.all([
        getEnvironmentalFilters(),
        getEnvironmentalDashboard(toDashboardFilters(filters)),
      ]);
      setFilterOptions(nextFilterOptions);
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
      const nextDashboard = await getEnvironmentalDashboard(toDashboardFilters(filters));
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
      const nextDashboard = await getEnvironmentalDashboard(toDashboardFilters(defaultFilters));
      setDashboard(nextDashboard);
      setMessage("Filtros limpiados. Se muestra de nuevo la información disponible para tu rol.");
    });
  }

  /**
   * Creates an environmental follow-up record for the selected group.
   *
   * @param event - Browser form submit event.
   */
  async function handleCreateRecord(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    if (!filterOptions) {
      return;
    }
    await runWork(async () => {
      const high = requiredRangeNumber(entryForm.high_result, 0, 100, "El porcentaje alto debe estar entre 0 y 100.");
      const medium = requiredRangeNumber(entryForm.medium_result, 0, 100, "El porcentaje medio debe estar entre 0 y 100.");
      const low = requiredRangeNumber(entryForm.low_result, 0, 100, "El porcentaje bajo debe estar entre 0 y 100.");
      if (high + medium + low > 100) {
        throw new Error("La suma de Alto, Medio y Bajo no puede superar 100%.");
      }

      const created = await createEnvironmentalRecord({
        year: requiredRangeNumber(entryForm.year, 2000, 2100, "Selecciona un año académico válido."),
        period: requiredRangeNumber(entryForm.period, 1, 4, "Selecciona un periodo académico válido."),
        group_id: requiredNumber(entryForm.group_id, "Selecciona el grupo académico."),
        strategy: requiredText(entryForm.strategy, "Describe la estrategia ambiental aplicada."),
        sdg_ids: requiredNumberList(entryForm.sdg_ids, "Selecciona al menos un ODS relacionado."),
        description: optionalText(entryForm.description),
        obtained_results: optionalText(entryForm.obtained_results),
        support_resource: optionalText(entryForm.support_resource),
        high_result: high,
        medium_result: medium,
        low_result: low,
        evidence: optionalText(entryForm.support_resource),
      });
      setLatestRecordIdForEvidence(created.id);
      setEntryForm(buildDefaultEntryForm());
      const nextDashboard = await getEnvironmentalDashboard(toDashboardFilters(filters));
      setDashboard(nextDashboard);
      setMessage("Registro ambiental guardado. Si ya existía una entrega para ese grupo y periodo, quedó actualizada.");
    });
  }

  /**
   * Uploads the selected evidence file to an existing environmental record.
   *
   * @param event - Browser form submit event.
   */
  async function handleUploadEvidence(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    await runWork(async () => {
      if (!evidenceFile) {
        throw new Error("Selecciona el archivo de evidencia que vas a cargar.");
      }
      if (!latestRecordIdForEvidence) {
        throw new Error("Guarda primero el registro ambiental. Después podrás adjuntar la evidencia aquí.");
      }
      assertEvidenceFileSize(evidenceFile);
      const created = await uploadEnvironmentalEvidence(latestRecordIdForEvidence, evidenceFile);
      setEvidenceFile(null);
      setMessage(`Evidencia cargada correctamente. ID de evidencia: ${created.id}.`);
      const nextDashboard = await getEnvironmentalDashboard(toDashboardFilters(filters));
      setDashboard(nextDashboard);
    });
  }

  /**
   * Downloads the filtered Environmental Word report.
   */
  async function handleDownloadReport(): Promise<void> {
    await runWork(async () => {
      const file = await downloadEnvironmentalWordReport(toDashboardFilters(filters), includeReportAttachments);
      const url = window.URL.createObjectURL(file.blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = file.filename ?? (includeReportAttachments ? "informe-dimension-ambiental-con-evidencias.zip" : "informe-dimension-ambiental.docx");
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
        <h2 className="panel-title">Dimensión Ambiental</h2>
        <p className="mt-2 text-sm text-[var(--text-muted)]">
          Tu rol actual no tiene permisos para consultar este módulo.
        </p>
      </section>
    );
  }

  return (
    <div className="space-y-5">
      <section className="flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="text-sm font-medium text-[var(--text-muted)]">Módulo 2</p>
          <h1 className="mt-1 text-2xl font-semibold tracking-normal">Seguimiento a la Dimensión Ambiental</h1>
          <p className="mt-2 max-w-3xl text-sm leading-6 text-[var(--text-muted)]">
            Registra estrategias ambientales por grupo, carga evidencias y consulta resultados por programa y periodo
            académico.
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
          options={filterOptions}
          setEntryForm={setEntryForm}
          setEvidenceFile={setEvidenceFile}
          onCreateRecord={handleCreateRecord}
          onUploadEvidence={handleUploadEvidence}
        />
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
          onApplyFilters={handleApplyFilters}
          onDownloadReport={handleDownloadReport}
          onResetFilters={handleResetFilters}
        />
      ) : null}
    </div>
  );
}

/**
 * Displays environmental filters, KPIs, result distribution, and recent records.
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
  dashboard: EnvironmentalDashboard | null;
  filters: FilterFormState;
  options: EnvironmentalFilterOptions;
  isWorking: boolean;
  setFilters: (filters: FilterFormState) => void;
  onApplyFilters: (event: FormEvent<HTMLFormElement>) => void;
  onResetFilters: () => Promise<void>;
}) {
  return (
    <div className="grid gap-4 xl:grid-cols-[320px_1fr]">
      <FilterPanel
        dashboard={dashboard}
        filters={filters}
        isWorking={isWorking}
        options={options}
        setFilters={setFilters}
        onReset={onResetFilters}
        onSubmit={onApplyFilters}
      />

      <div className="space-y-4">
        <section className="grid gap-4 md:grid-cols-5">
          <MetricCard label="Registros" value={dashboard?.kpis.records_count ?? 0} />
          <MetricCard label="Grupos" value={dashboard?.kpis.groups_count ?? 0} />
          <MetricCard label="Docentes" value={dashboard?.kpis.teachers_count ?? 0} />
          <MetricCard label="Espacios" value={dashboard?.kpis.subjects_count ?? 0} />
          <MetricCard label="Evidencias" value={dashboard?.kpis.evidence_count ?? 0} />
        </section>

        <section className="panel">
          <div className="flex items-center justify-between">
            <h2 className="panel-title">Distribución de resultados</h2>
            <BarChart3 aria-hidden="true" className="h-4 w-4 text-[var(--brand-accent)]" />
          </div>
          <ResultDistribution distribution={dashboard?.result_distribution ?? { high: 0, medium: 0, low: 0 }} />
        </section>

        <section className="panel">
          <h2 className="panel-title">Registros recientes</h2>
          <DataTable
            emptyText="No hay registros ambientales para los filtros actuales."
            headers={["Periodo", "Programa", "Espacio", "Grupo", "Docente", "ODS", "Evidencias"]}
            rows={(dashboard?.records ?? []).slice(0, 10).map((record) => [
              `${record.year}-${record.period}`,
              record.program_name,
              record.subject_name,
              record.group_name,
              record.teacher_name,
              record.sdg_names || record.sdg_name,
              String(record.evidence_files_count ?? 0),
            ])}
          />
        </section>
      </div>
    </div>
  );
}

/**
 * Renders the teacher entry form and evidence upload panel.
 */
function CaptureSection({
  entryForm,
  evidenceFile,
  latestRecordIdForEvidence,
  options,
  isWorking,
  setEntryForm,
  setEvidenceFile,
  onCreateRecord,
  onUploadEvidence,
}: {
  entryForm: EntryFormState;
  evidenceFile: File | null;
  latestRecordIdForEvidence: number | null;
  options: EnvironmentalFilterOptions;
  isWorking: boolean;
  setEntryForm: (entryForm: EntryFormState) => void;
  setEvidenceFile: (file: File | null) => void;
  onCreateRecord: (event: FormEvent<HTMLFormElement>) => void;
  onUploadEvidence: (event: FormEvent<HTMLFormElement>) => void;
}) {
  const activeSemesterGroups = getLatestAcademicPeriodGroups(options.groups);
  const selectedGroup = options.groups.find((group) => String(group.id) === entryForm.group_id);
  const totalResult =
    (toOptionalNumber(entryForm.high_result) ?? 0) +
    (toOptionalNumber(entryForm.medium_result) ?? 0) +
    (toOptionalNumber(entryForm.low_result) ?? 0);
  const remainingResult = Math.max(100 - totalResult, 0);

  /**
   * Updates the selected group and copies its academic period when available.
   *
   * @param value - Selected group identifier.
   */
  function handleGroupChange(value: string): void {
    const group = activeSemesterGroups.find((item) => String(item.id) === value);
    setEntryForm({
      ...entryForm,
      group_id: value,
      year: group?.year ? String(group.year) : entryForm.year,
      period: group?.period ? String(group.period) : entryForm.period,
    });
  }

  return (
    <div className="grid gap-4 xl:grid-cols-[1fr_380px]">
      <section className="panel">
        <h2 className="panel-title">Registrar estrategia ambiental</h2>
        <p className="mt-2 text-sm leading-6 text-[var(--text-muted)]">
          Diligencia un registro por grupo cuando se haya aplicado una estrategia, actividad o contenido asociado a la
          dimensión ambiental y sostenible.
        </p>
        <form className="mt-5 grid gap-4" onSubmit={onCreateRecord}>
          <div className="grid gap-4 lg:grid-cols-1">
            <OptionSelect
              label="Grupo"
              options={activeSemesterGroups}
              placeholder="Selecciona el grupo donde se aplicó la estrategia"
              required
              value={entryForm.group_id}
              onChange={handleGroupChange}
            />
          </div>
          <CheckboxGroup
            label="ODS trabajados"
            options={options.sdgs}
            values={entryForm.sdg_ids}
            onChange={(values) => setEntryForm({ ...entryForm, sdg_ids: values })}
          />

          <div className="grid gap-4 md:grid-cols-3">
            <FormSelect
              label="Año académico"
              options={buildYearSelectOptions(options, null, true)}
              required
              value={entryForm.year}
              onChange={(value) => setEntryForm({ ...entryForm, year: value })}
            />
            <FormSelect
              label="Periodo"
              options={buildPeriodSelectOptions(options)}
              required
              value={entryForm.period}
              onChange={(value) => setEntryForm({ ...entryForm, period: value })}
            />
            <ReadonlyField label="Docente del grupo" value={selectedGroup?.teacher_name ?? "Se define al seleccionar grupo"} />
          </div>
          <p className="text-xs leading-5 text-[var(--text-muted)]">
            Solo se muestran grupos activos del periodo académico más reciente en tu alcance docente.
          </p>

          <FormTextarea
            label="Estrategia"
            placeholder="Ejemplo: análisis de casos sobre gestión de residuos, transición energética o consumo responsable."
            required
            value={entryForm.strategy}
            onChange={(value) => setEntryForm({ ...entryForm, strategy: value })}
          />

          <FormTextarea
            label="Descripción"
            placeholder="Describe qué se hizo en clase, cómo se integró la dimensión ambiental y qué actividad desarrollaron los estudiantes."
            value={entryForm.description}
            onChange={(value) => setEntryForm({ ...entryForm, description: value })}
          />

          <FormTextarea
            label="Resultados obtenidos"
            placeholder="Resume los aprendizajes, productos, reflexiones o cambios observados en el grupo."
            value={entryForm.obtained_results}
            onChange={(value) => setEntryForm({ ...entryForm, obtained_results: value })}
          />

          <FormTextarea
            label="Recurso de apoyo"
            placeholder="Pega un enlace, nombre de archivo, guía, video, repositorio o material utilizado como soporte."
            value={entryForm.support_resource}
            onChange={(value) => setEntryForm({ ...entryForm, support_resource: value })}
          />

          <div>
            <div className="grid gap-4 md:grid-cols-3">
              <FormInput
                label="% Alto"
                max="100"
                min="0"
                placeholder="Ejemplo: 40"
                required
                type="number"
                value={entryForm.high_result}
                onChange={(value) => setEntryForm({ ...entryForm, high_result: value })}
              />
              <FormInput
                label="% Medio"
                max="100"
                min="0"
                placeholder="Ejemplo: 45"
                required
                type="number"
                value={entryForm.medium_result}
                onChange={(value) => setEntryForm({ ...entryForm, medium_result: value })}
              />
              <FormInput
                label="% Bajo"
                max="100"
                min="0"
                placeholder="Ejemplo: 15"
                required
                type="number"
                value={entryForm.low_result}
                onChange={(value) => setEntryForm({ ...entryForm, low_result: value })}
              />
            </div>
            <p className={`mt-2 text-xs ${totalResult > 100 ? "text-red-600" : "text-[var(--text-muted)]"}`}>
              Total reportado: {totalResult}%. Disponible sin superar 100%: {remainingResult}%.
            </p>
          </div>

          <button className="primary-button w-full md:w-fit md:px-5" disabled={isWorking} type="submit">
            {isWorking ? <Loader2 aria-hidden="true" className="h-5 w-5 animate-spin" /> : <Save aria-hidden="true" className="h-5 w-5" />}
            Guardar registro
          </button>
        </form>
      </section>

      <section className="space-y-4">
        <div className="panel">
          <h2 className="panel-title">Cargar evidencia</h2>
          <p className="mt-2 text-sm leading-6 text-[var(--text-muted)]">
            Las evidencias quedan separadas por módulo y por registro para que los archivos no se mezclen entre grupos o
            periodos. Primero guarda el registro; luego adjunta aquí el soporte. El líder curricular revisará la evidencia
            y podrá aprobarla, pedir ajustes o rechazarla con observaciones.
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
              : "Guarda primero el registro ambiental para habilitar la carga de evidencia."}
          </div>
          <form className="mt-5 grid gap-4" onSubmit={onUploadEvidence}>
            <FileInput file={evidenceFile} onChange={setEvidenceFile} />
            <button className="secondary-button w-full" disabled={isWorking || !latestRecordIdForEvidence} type="submit">
              <UploadCloud aria-hidden="true" className="h-5 w-5" />
              Subir evidencia
            </button>
          </form>
        </div>
      </section>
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
  dashboard: EnvironmentalDashboard | null;
  filters: FilterFormState;
  includeAttachments: boolean;
  options: EnvironmentalFilterOptions;
  isWorking: boolean;
  setFilters: (filters: FilterFormState) => void;
  setIncludeAttachments: (value: boolean) => void;
  onApplyFilters: (event: FormEvent<HTMLFormElement>) => void;
  onResetFilters: () => Promise<void>;
  onDownloadReport: () => Promise<void>;
}) {
  return (
    <div className="grid gap-4 xl:grid-cols-[320px_1fr]">
      <FilterPanel
        dashboard={dashboard}
        filters={filters}
        isWorking={isWorking}
        options={options}
        setFilters={setFilters}
        onReset={onResetFilters}
        onSubmit={onApplyFilters}
      />

      <section className="panel">
        <div className="flex flex-col gap-4 md:flex-row md:items-start md:justify-between">
          <div>
            <h2 className="panel-title">Reporte Word institucional</h2>
            <p className="mt-2 max-w-2xl text-sm leading-6 text-[var(--text-muted)]">
              Genera el informe con portada institucional, introducción, objetivo, metodología, tabla por semestre y
              espacio académico, gráfica complementaria y detalle por grupo. El Word siempre relaciona las evidencias
              entregadas; si marcas adjuntos se descargará un ZIP con los archivos disponibles.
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

        <div className="mt-6 grid gap-4 md:grid-cols-3">
          <MetricCard label="Registros en el informe" value={dashboard?.kpis.records_count ?? 0} />
          <MetricCard label="Espacios académicos" value={dashboard?.kpis.subjects_count ?? 0} />
          <MetricCard label="Evidencias adjuntas" value={dashboard?.kpis.evidence_count ?? 0} />
        </div>

        <div className="mt-6">
          <DataTable
            emptyText="Aplica filtros o registra información para previsualizar lo que irá al informe."
            headers={["Semestre", "Espacio académico", "Descripción", "Resultados", "Recurso"]}
            rows={(dashboard?.records ?? []).slice(0, 8).map((record) => [
              String(record.semester ?? ""),
              record.subject_name,
              record.description || record.strategy || "Sin descripción",
              record.obtained_results || "Sin resultados cualitativos",
              record.support_resource || record.evidence || "Sin recurso",
            ])}
          />
        </div>
      </section>
    </div>
  );
}

/**
 * Renders the reusable environmental filter form.
 */
function FilterPanel({
  dashboard,
  filters,
  options,
  isWorking,
  setFilters,
  onSubmit,
  onReset,
}: {
  dashboard: EnvironmentalDashboard | null;
  filters: FilterFormState;
  options: EnvironmentalFilterOptions;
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
        <Leaf aria-hidden="true" className="h-4 w-4 text-[var(--brand-accent)]" />
      </div>

      <FormSelect
        label="Año"
        options={[{ value: "", label: "Todos los años" }, ...buildYearSelectOptions(options, dashboard, false)]}
        required={false}
        value={filters.year}
        onChange={(value) => updateFilter("year", value)}
      />
      <FormSelect
        label="Periodo"
        options={[{ value: "", label: "Todos los periodos" }, ...buildPeriodSelectOptions(options)]}
        required={false}
        value={filters.period}
        onChange={(value) => updateFilter("period", value)}
      />
      <OptionSelect
        label="Programa"
        options={options.programs}
        placeholder="Todos los programas"
        required={false}
        value={filters.program_id}
        onChange={(value) => updateFilter("program_id", value)}
      />
      <OptionSelect
        label="Espacio académico"
        options={options.subjects}
        placeholder="Todos los espacios"
        required={false}
        value={filters.subject_id}
        onChange={(value) => updateFilter("subject_id", value)}
      />
      <OptionSelect
        label="Grupo"
        options={scopedGroups}
        placeholder="Todos los grupos"
        required={false}
        value={filters.group_id}
        onChange={(value) => updateFilter("group_id", value)}
      />
      <OptionSelect
        label="Docente"
        options={options.teachers}
        placeholder="Todos los docentes"
        required={false}
        value={filters.teacher_id}
        onChange={(value) => updateFilter("teacher_id", value)}
      />
      <OptionSelect
        label="ODS"
        options={options.sdgs}
        placeholder="Todos los ODS"
        required={false}
        value={filters.sdg_id}
        onChange={(value) => updateFilter("sdg_id", value)}
      />

      <div className="grid grid-cols-2 gap-2 pt-2">
        <button className="primary-button" disabled={isWorking} type="submit">
          Aplicar
        </button>
        <button className="secondary-button" disabled={isWorking} type="button" onClick={() => void onReset()}>
          <RotateCcw aria-hidden="true" className="h-4 w-4" />
          Limpiar
        </button>
      </div>
    </form>
  );
}

/**
 * Renders horizontal result bars for high, medium, and low values.
 */
function ResultDistribution({ distribution }: { distribution: { high: number; medium: number; low: number } }) {
  const rows = [
    { label: "Alto", value: distribution.high, color: "bg-[var(--brand-info)]" },
    { label: "Medio", value: distribution.medium, color: "bg-[var(--brand-accent)]" },
    { label: "Bajo", value: distribution.low, color: "bg-[#d6a629]" },
  ];

  return (
    <div className="mt-4 space-y-4">
      {rows.map((row) => (
        <div className="space-y-1" key={row.label}>
          <div className="flex gap-3 text-sm">
            <span className="min-w-16 font-semibold">{row.label}</span>
            <span className="ml-auto font-semibold">{formatPercent(row.value)}</span>
          </div>
          <div className="h-3 rounded-full bg-[var(--surface-muted)]">
            <div className={`h-3 rounded-full ${row.color}`} style={{ width: `${Math.max(Number(row.value), 3)}%` }} />
          </div>
        </div>
      ))}
    </div>
  );
}

/**
 * Renders an evidence file input with selected file feedback.
 */
function FileInput({ file, onChange }: { file: File | null; onChange: (file: File | null) => void }) {
  return (
    <label className="block">
      <FieldLabel label="Archivo de evidencia" required />
      <div className="grid min-h-32 place-items-center rounded-md border border-dashed border-[var(--border-strong)] bg-[var(--surface-muted)] px-4 py-5 text-center">
        <FileUp aria-hidden="true" className="mx-auto h-8 w-8 text-[var(--brand-accent)]" />
        <p className="mt-2 text-sm font-semibold">{file ? file.name : "Selecciona PDF, imagen, Word, Excel u otro soporte"}</p>
        <p className="mt-1 text-xs text-[var(--text-muted)]">
          El archivo se guardará asociado al registro ambiental vigente. {EVIDENCE_FILE_SIZE_HELP_TEXT}
        </p>
        <input
          className="mt-4 block w-full text-sm text-[var(--text-muted)]"
          required
          type="file"
          onChange={(event) => onChange(event.target.files?.[0] ?? null)}
        />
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
          <tr>
            {headers.map((header) => (
              <th className="border-b border-[var(--border-soft)] px-3 py-3 font-bold text-[var(--text-muted)]" key={header}>
                {header}
              </th>
            ))}
          </tr>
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
    <button className={`tab-button ${active ? "tab-button-active" : ""}`} type="button" onClick={onClick}>
      {label}
    </button>
  );
}

/**
 * Renders a text or numeric input with label and validation mark.
 */
function FormInput({
  label,
  value,
  onChange,
  placeholder,
  required = true,
  type = "text",
  min,
  max,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  placeholder: string;
  required?: boolean;
  type?: string;
  min?: string;
  max?: string;
}) {
  return (
    <label className="block">
      <FieldLabel label={label} required={required} />
      <input
        className="form-input"
        max={max}
        min={min}
        placeholder={placeholder}
        required={required}
        type={type}
        value={value}
        onChange={(event) => onChange(event.target.value)}
      />
    </label>
  );
}

/**
 * Renders a textarea with label and validation mark.
 */
function FormTextarea({
  label,
  value,
  onChange,
  placeholder,
  required = false,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  placeholder: string;
  required?: boolean;
}) {
  return (
    <label className="block">
      <FieldLabel label={label} required={required} />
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
 * Renders a native select field.
 */
function FormSelect({
  label,
  value,
  onChange,
  options,
  required = true,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  options: Array<{ value: string; label: string }>;
  required?: boolean;
}) {
  return (
    <label className="block">
      <FieldLabel label={label} required={required} />
      <select
        className="form-input form-select"
        required={required}
        value={value}
        onChange={(event) => onChange(event.target.value)}
      >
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
 * Renders a select field backed by backend option rows.
 */
function OptionSelect({
  label,
  options,
  value,
  onChange,
  placeholder,
  required = true,
}: {
  label: string;
  options: EnvironmentalFilterOption[];
  value: string;
  onChange: (value: string) => void;
  placeholder: string;
  required?: boolean;
}) {
  return (
    <FormSelect
      label={label}
      options={[
        { value: "", label: placeholder },
        ...options.map((option) => ({
          value: String(option.id),
          label: formatOptionLabel(option),
        })),
      ]}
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
 * Renders a multi-select checkbox group for SDGs worked in one record.
 */
function CheckboxGroup({
  label,
  options,
  values,
  onChange,
}: {
  label: string;
  options: EnvironmentalFilterOption[];
  values: string[];
  onChange: (values: string[]) => void;
}) {
  function toggleValue(value: string, checked: boolean): void {
    const nextValues = checked
      ? [...new Set([...values, value])]
      : values.filter((item) => item !== value);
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
  return (
    <span className="form-label">
      {label}
      {required ? <span className="required-mark"> *</span> : null}
    </span>
  );
}

/**
 * Renders dismissible feedback messages.
 */
function Feedback({ error, message, onDismiss }: { error: string | null; message: string | null; onDismiss: () => void }) {
  if (!error && !message) {
    return null;
  }
  return (
    <div
      className={`flex items-start justify-between gap-3 rounded-md border px-4 py-3 text-sm ${
        error
          ? "border-red-300 bg-red-50 text-red-900 dark:border-red-900/60 dark:bg-red-950/40 dark:text-red-100"
          : "border-emerald-300 bg-emerald-50 text-emerald-900 dark:border-emerald-900/60 dark:bg-emerald-950/40 dark:text-emerald-100"
      }`}
    >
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
    <div className="mt-4 rounded-md border border-dashed border-[var(--border-strong)] bg-[var(--surface-muted)] px-4 py-8 text-center text-sm text-[var(--text-muted)]">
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
        <p className="mt-3 text-sm font-semibold">Cargando Dimensión Ambiental</p>
      </div>
    </section>
  );
}

/**
 * Converts filter form state into backend query filters.
 */
function toDashboardFilters(filters: FilterFormState): EnvironmentalDashboardFilters {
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
    sdg_id: toOptionalNumber(filters.sdg_id),
  };
}

function getScopedGroupOptions(groups: EnvironmentalFilterOption[], filters: FilterFormState): EnvironmentalFilterOption[] {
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
 * Keeps capture focused on the latest academic period available in the scoped group catalog.
 */
function getLatestAcademicPeriodGroups(groups: EnvironmentalFilterOption[]): EnvironmentalFilterOption[] {
  const sortableGroups = groups.filter((group) => isNumber(group.year) && isNumber(group.period));
  if (!sortableGroups.length) {
    return groups;
  }
  const latest = sortableGroups.reduce((current, group) => {
    const groupKey = Number(group.year) * 10 + Number(group.period);
    const currentKey = Number(current.year) * 10 + Number(current.period);
    return groupKey > currentKey ? group : current;
  }, sortableGroups[0]);
  return groups.filter((group) => group.year === latest.year && group.period === latest.period);
}

function isNumber(value: number | undefined): value is number {
  return typeof value === "number" && Number.isFinite(value);
}

/**
 * Builds selectable academic years from existing data and optional editable range.
 */
function buildYearSelectOptions(
  options: EnvironmentalFilterOptions,
  dashboard: EnvironmentalDashboard | null,
  includeEditableRange: boolean,
): Array<{ value: string; label: string }> {
  const currentYear = new Date().getFullYear();
  const years = new Set<number>();
  for (const group of options.groups) {
    if (group.year) {
      years.add(group.year);
    }
  }
  for (const record of dashboard?.records ?? []) {
    years.add(record.year);
  }
  if (includeEditableRange) {
    for (let year = currentYear - 2; year <= currentYear + 4; year += 1) {
      years.add(year);
    }
  }
  return Array.from(years)
    .sort((a, b) => b - a)
    .map((year) => ({ value: String(year), label: String(year) }));
}

/**
 * Builds selectable academic periods.
 */
function buildPeriodSelectOptions(options: EnvironmentalFilterOptions): Array<{ value: string; label: string }> {
  const periods = new Set<number>([1, 2]);
  for (const group of options.groups) {
    if (group.period) {
      periods.add(group.period);
    }
  }
  return Array.from(periods)
    .sort((a, b) => a - b)
    .map((period) => ({ value: String(period), label: `Periodo ${period}` }));
}

/**
 * Formats a backend option according to the metadata it contains.
 */
function formatOptionLabel(option: EnvironmentalFilterOption): string {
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

/**
 * Validates a required list of numeric values.
 */
function requiredNumberList(values: string[], message: string): number[] {
  const numbers = values
    .map((value) => Number(value))
    .filter((value) => Number.isFinite(value));
  if (!numbers.length) {
    throw new Error(message);
  }
  return numbers;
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
 * Formats a percentage value for display.
 */
function formatPercent(value: number): string {
  return `${Number(value || 0).toFixed(0)}%`;
}

/**
 * Returns a readable message from an unknown thrown value.
 */
function getMessage(error: unknown): string {
  if (error instanceof Error) {
    return error.message;
  }
  return "No fue posible completar la acción. Intenta nuevamente.";
}
