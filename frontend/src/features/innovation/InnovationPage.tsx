import {
  BarChart3,
  Download,
  FileUp,
  Loader2,
  RefreshCw,
  Rocket,
  RotateCcw,
  Save,
  UploadCloud,
  X,
} from "lucide-react";
import { FormEvent, useEffect, useMemo, useState } from "react";

import {
  createInnovationRecord,
  downloadInnovationWordReport,
  getInnovationDashboard,
  getInnovationFilters,
  uploadInnovationEvidence,
} from "./innovation-api";
import { EVIDENCE_FILE_SIZE_HELP_TEXT, assertEvidenceFileSize } from "../../lib/evidence";
import { buildNormalizedRoleSet, getNormalizedUserRoles, roleSetIntersects } from "../../lib/roles";
import type { AuthSession } from "../../types/auth";
import type {
  InnovationDashboard,
  InnovationDashboardFilters,
  InnovationFilterOption,
  InnovationFilterOptions,
} from "../../types/innovation";

type InnovationPageProps = {
  session: AuthSession;
};

type InnovationTab = "dashboard" | "capture" | "reports";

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
  responsible_id: string;
};

type EntryFormState = {
  year: string;
  period: string;
  group_id: string;
  implemented: string;
  strategy: string;
  description: string;
  evidence_note: string;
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
  responsible_id: "",
};

/**
 * Builds an empty Innovation entry form.
 *
 * @returns Empty entry form state.
 */
function buildDefaultEntryForm(): EntryFormState {
  return {
    year: String(new Date().getFullYear()),
    period: "1",
    group_id: "",
    implemented: "true",
    strategy: "",
    description: "",
    evidence_note: "",
    high_result: "",
    medium_result: "",
    low_result: "",
  };
}

/**
 * Renders the Entrepreneurship and Innovation follow-up module.
 *
 * @param props - Current authenticated session.
 */
export function InnovationPage({ session }: InnovationPageProps) {
  const [activeTab, setActiveTab] = useState<InnovationTab>("dashboard");
  const [filters, setFilters] = useState<FilterFormState>(defaultFilters);
  const [filterOptions, setFilterOptions] = useState<InnovationFilterOptions | null>(null);
  const [dashboard, setDashboard] = useState<InnovationDashboard | null>(null);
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
        const [nextFilterOptions, nextDashboard] = await Promise.all([
          getInnovationFilters(),
          getInnovationDashboard(toDashboardFilters(defaultFilters)),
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
   * Reloads filters and dashboard data.
   */
  async function loadInitialData(): Promise<void> {
    setIsLoading(true);
    setError(null);
    try {
      const [nextFilterOptions, nextDashboard] = await Promise.all([
        getInnovationFilters(),
        getInnovationDashboard(toDashboardFilters(filters)),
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
      const nextDashboard = await getInnovationDashboard(toDashboardFilters(filters));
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
      const nextDashboard = await getInnovationDashboard(toDashboardFilters(defaultFilters));
      setDashboard(nextDashboard);
      setMessage("Filtros limpiados. Se muestra de nuevo la información disponible para tu rol.");
    });
  }

  /**
   * Creates one Innovation record for the teacher's academic group.
   *
   * @param event - Browser form submit event.
   */
  async function handleCreateRecord(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    await runWork(async () => {
      const implemented = entryForm.implemented === "true";
      const high = implemented ? requiredRangeNumber(entryForm.high_result, 0, 100, "El porcentaje alto debe estar entre 0 y 100.") : null;
      const medium = implemented ? requiredRangeNumber(entryForm.medium_result, 0, 100, "El porcentaje medio debe estar entre 0 y 100.") : null;
      const low = implemented ? requiredRangeNumber(entryForm.low_result, 0, 100, "El porcentaje bajo debe estar entre 0 y 100.") : null;
      if (implemented && high !== null && medium !== null && low !== null && high + medium + low > 100) {
        throw new Error("La suma de Alto, Medio y Bajo no puede superar 100%.");
      }

      const created = await createInnovationRecord({
        year: requiredRangeNumber(entryForm.year, 2000, 2100, "Selecciona un año académico válido."),
        period: requiredRangeNumber(entryForm.period, 1, 4, "Selecciona un periodo académico válido."),
        program_id: null,
        group_id: requiredNumber(entryForm.group_id, "Selecciona el grupo académico."),
        implemented,
        strategy: implemented ? requiredText(entryForm.strategy, "Escribe el nombre corto o tipo de iniciativa.") : null,
        description: implemented
          ? requiredText(entryForm.description, "Describe la iniciativa de emprendimiento o innovación desarrollada.")
          : null,
        high_result: high,
        medium_result: medium,
        low_result: low,
        evidence: implemented ? optionalText(entryForm.evidence_note) : null,
      });
      setLatestRecordIdForEvidence(implemented ? created.id : null);
      setEntryForm(buildDefaultEntryForm());
      const nextDashboard = await getInnovationDashboard(toDashboardFilters(filters));
      setDashboard(nextDashboard);
      setMessage(
        implemented
          ? "Registro de innovación guardado. Ya puedes cargar evidencia para ese registro."
          : "Registro de innovación guardado como no implementado. No se solicitará evidencia para este caso.",
      );
    });
  }

  /**
   * Uploads the selected evidence file to the latest Innovation record.
   *
   * @param event - Browser form submit event.
   */
  async function handleUploadEvidence(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    await runWork(async () => {
      if (!latestRecordIdForEvidence) {
        throw new Error("Guarda primero el registro. Después podrás adjuntar la evidencia aquí.");
      }
      if (!evidenceFile) {
        throw new Error("Selecciona el archivo de evidencia que vas a cargar.");
      }
      assertEvidenceFileSize(evidenceFile);
      const created = await uploadInnovationEvidence(latestRecordIdForEvidence, evidenceFile);
      setEvidenceFile(null);
      setMessage(`Evidencia cargada correctamente. ID de evidencia: ${created.id}.`);
      const nextDashboard = await getInnovationDashboard(toDashboardFilters(filters));
      setDashboard(nextDashboard);
    });
  }

  /**
   * Downloads the filtered Innovation report.
   */
  async function handleDownloadReport(): Promise<void> {
    await runWork(async () => {
      const file = await downloadInnovationWordReport(toDashboardFilters(filters), includeReportAttachments);
      const url = window.URL.createObjectURL(file.blob);
      const link = document.createElement("a");
      link.href = url;
      link.download =
        file.filename ??
        (includeReportAttachments
          ? "informe-emprendimiento-innovacion-con-evidencias.zip"
          : "informe-emprendimiento-innovacion.docx");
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
        <h2 className="panel-title">Emprendimiento e Innovación</h2>
        <p className="mt-2 text-sm text-[var(--text-muted)]">Tu rol actual no tiene permisos para consultar este módulo.</p>
      </section>
    );
  }

  return (
    <div className="space-y-5">
      <section className="flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="text-sm font-medium text-[var(--text-muted)]">Módulo 7</p>
          <h1 className="mt-1 text-2xl font-semibold tracking-normal">
            Seguimiento de Iniciativas de Emprendimiento e Innovación
          </h1>
          <p className="mt-2 max-w-3xl text-sm leading-6 text-[var(--text-muted)]">
            Consolida iniciativas por grupo, registra resultados y genera informes institucionales con evidencias anexas
            cuando aplique.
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
 * Displays filters, KPIs, initiative distribution, and recent records.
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
  dashboard: InnovationDashboard | null;
  filters: FilterFormState;
  options: InnovationFilterOptions;
  isWorking: boolean;
  setFilters: (filters: FilterFormState) => void;
  onApplyFilters: (event: FormEvent<HTMLFormElement>) => void;
  onResetFilters: () => Promise<void>;
}) {
  const maxInitiativeCount = Math.max(...(dashboard?.initiative_distribution.map((row) => Number(row.total)) ?? [1]), 1);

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
        <section className="grid gap-4 md:grid-cols-6">
          <MetricCard label="Registros" value={dashboard?.kpis.records_count ?? 0} />
          <MetricCard label="Programas" value={dashboard?.kpis.programs_count ?? 0} />
          <MetricCard label="Grupos" value={dashboard?.kpis.groups_count ?? 0} />
          <MetricCard label="Responsables" value={dashboard?.kpis.people_count ?? 0} />
          <MetricCard label="Espacios" value={dashboard?.kpis.subjects_count ?? 0} />
          <MetricCard label="Evidencias" value={dashboard?.kpis.evidence_count ?? 0} />
        </section>

        <section className="panel">
          <div className="flex items-center justify-between">
            <h2 className="panel-title">Iniciativas reportadas</h2>
            <BarChart3 aria-hidden="true" className="h-4 w-4 text-[var(--brand-accent)]" />
          </div>
          <div className="mt-4 space-y-3">
            {dashboard?.initiative_distribution.length ? (
              dashboard.initiative_distribution.slice(0, 10).map((row) => (
                <div className="space-y-1" key={row.initiative_name}>
                  <div className="flex gap-3 text-sm">
                    <span className="line-clamp-1 font-semibold">{row.initiative_name}</span>
                    <span className="ml-auto font-semibold">{row.total}</span>
                  </div>
                  <div className="h-2 rounded-full bg-[var(--surface-muted)]">
                    <div
                      className="h-2 rounded-full bg-[var(--brand-info)]"
                      style={{ width: `${Math.max((Number(row.total) / maxInitiativeCount) * 100, 4)}%` }}
                    />
                  </div>
                </div>
              ))
            ) : (
              <EmptyState text="Aún no hay iniciativas para los filtros seleccionados." />
            )}
          </div>
        </section>

        <section className="panel">
          <h2 className="panel-title">Distribución de resultados</h2>
          <ResultDistribution distribution={dashboard?.result_distribution ?? { high: 0, medium: 0, low: 0 }} />
        </section>

        <section className="panel">
          <h2 className="panel-title">Registros recientes</h2>
          <DataTable
            emptyText="No hay registros de emprendimiento e innovación para los filtros actuales."
            headers={["Periodo", "Programa", "Espacio", "Grupo", "Implementó", "Iniciativa", "Responsable", "Evidencias"]}
            rows={(dashboard?.records ?? []).slice(0, 10).map((record) => [
              `${record.year}-${record.period}`,
              record.program_name,
              record.subject_name || "Sin espacio",
              record.group_name || "Sin grupo",
              record.implemented ? "Sí" : "No",
              record.strategy,
              record.responsible_name,
              String(record.evidence_files_count ?? 0),
            ])}
          />
        </section>
      </div>
    </div>
  );
}

/**
 * Renders record capture and evidence upload panels.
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
  options: InnovationFilterOptions;
  isWorking: boolean;
  setEntryForm: (entryForm: EntryFormState) => void;
  setEvidenceFile: (file: File | null) => void;
  onCreateRecord: (event: FormEvent<HTMLFormElement>) => void;
  onUploadEvidence: (event: FormEvent<HTMLFormElement>) => void;
}) {
  const selectedGroup = options.groups.find((group) => String(group.id) === entryForm.group_id);
  const implemented = entryForm.implemented === "true";
  const totalResult =
    (toOptionalNumber(entryForm.high_result) ?? 0) +
    (toOptionalNumber(entryForm.medium_result) ?? 0) +
    (toOptionalNumber(entryForm.low_result) ?? 0);

  /**
   * Updates the selected group and copies its academic period when available.
   *
   * @param value - Selected group identifier.
   */
  function handleGroupChange(value: string): void {
    const group = options.groups.find((item) => String(item.id) === value);
    setEntryForm({
      ...entryForm,
      group_id: value,
      year: group?.year ? String(group.year) : entryForm.year,
      period: group?.period ? String(group.period) : entryForm.period,
    });
  }

  return (
    <div className="grid gap-4 xl:grid-cols-[1fr_400px]">
      <section className="panel">
        <h2 className="panel-title">Registrar iniciativa</h2>
        <p className="mt-2 text-sm leading-6 text-[var(--text-muted)]">
          Registra la iniciativa en el grupo donde se desarrolló. Tu líder curricular revisará la evidencia y podrá
          aprobarla, solicitar ajustes o rechazarla.
        </p>
        <form className="mt-5 grid gap-4" onSubmit={onCreateRecord}>
          <FormSelect
            label="Implementó iniciativa"
            options={[
              { value: "true", label: "Sí, se implementó" },
              { value: "false", label: "No se implementó en este periodo" },
            ]}
            required
            value={entryForm.implemented}
            onChange={(value) => setEntryForm({ ...entryForm, implemented: value })}
          />

          <OptionSelect
            label="Grupo"
            options={options.groups}
            placeholder="Selecciona el grupo donde se desarrolló la iniciativa"
            required
            value={entryForm.group_id}
            onChange={handleGroupChange}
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
            <ReadonlyField
              label="Docente del grupo"
              value={selectedGroup?.teacher_name ?? "Se define al seleccionar grupo"}
            />
          </div>

          {implemented ? (
            <>
              <FormInput
                label="Nombre o tipo de iniciativa"
                placeholder="Ejemplo: Feria de prototipos, reto de innovación, semillero, mentoría, ideatón"
                required
                value={entryForm.strategy}
                onChange={(value) => setEntryForm({ ...entryForm, strategy: value })}
              />
              <FormTextarea
                label="Descripción de iniciativas"
                placeholder="Describe qué se desarrolló, quién participó, cómo se articuló con el espacio académico o programa y qué producto, prototipo, idea o solución se obtuvo."
                required
                value={entryForm.description}
                onChange={(value) => setEntryForm({ ...entryForm, description: value })}
              />
              <FormTextarea
                label="Nota de evidencia o enlace"
                placeholder="Opcional: pega enlace a carpeta institucional, acta, repositorio, presentación, rúbrica, fotografías o producto entregado. También puedes cargar archivo en el panel derecho."
                value={entryForm.evidence_note}
                onChange={(value) => setEntryForm({ ...entryForm, evidence_note: value })}
              />

              <div>
                <div className="grid gap-4 md:grid-cols-3">
                  <FormInput
                    label="% Alto"
                    max="100"
                    min="0"
                    placeholder="Ejemplo: 50"
                    required
                    type="number"
                    value={entryForm.high_result}
                    onChange={(value) => setEntryForm({ ...entryForm, high_result: value })}
                  />
                  <FormInput
                    label="% Medio"
                    max="100"
                    min="0"
                    placeholder="Ejemplo: 35"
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
                  Total reportado: {totalResult}%. La suma no debe superar 100%.
                </p>
              </div>
            </>
          ) : (
            <div className="rounded-md border border-amber-300 bg-amber-50 px-4 py-3 text-sm leading-6 text-amber-900 dark:border-amber-900/60 dark:bg-amber-950/40 dark:text-amber-100">
              No todos los espacios académicos implementan actividades de emprendimiento o innovación en cada periodo.
              Sin embargo, es importante promover experiencias que conecten a los estudiantes con la creatividad, la
              identificación de oportunidades, la solución de problemas y el desarrollo de propuestas con valor para su
              contexto.
            </div>
          )}

          <button className="primary-button w-full md:w-fit md:px-5" disabled={isWorking} type="submit">
            {isWorking ? <Loader2 aria-hidden="true" className="h-5 w-5 animate-spin" /> : <Save aria-hidden="true" className="h-5 w-5" />}
            Guardar registro
          </button>
        </form>
      </section>

      <section className="space-y-4">
        {implemented ? (
        <div className="panel">
          <h2 className="panel-title">Cargar evidencia</h2>
          <p className="mt-2 text-sm leading-6 text-[var(--text-muted)]">
            Primero guarda el registro. Luego adjunta soportes como actas, fotografías, presentaciones, productos,
            prototipos, rúbricas, repositorios o listados de asistencia.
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
              : "Guarda primero el registro para habilitar la carga de evidencia."}
          </div>
          <form className="mt-5 grid gap-4" onSubmit={onUploadEvidence}>
            <FileInput
              file={evidenceFile}
              helpText="El archivo se guardará asociado al registro de emprendimiento e innovación vigente."
              onChange={setEvidenceFile}
            />
            <button className="secondary-button w-full" disabled={isWorking || !latestRecordIdForEvidence} type="submit">
              <UploadCloud aria-hidden="true" className="h-5 w-5" />
              Subir evidencia
            </button>
          </form>
        </div>
        ) : null}
      </section>
    </div>
  );
}

/**
 * Renders report filters, context summary, and Word or ZIP download action.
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
  dashboard: InnovationDashboard | null;
  filters: FilterFormState;
  includeAttachments: boolean;
  options: InnovationFilterOptions;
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
              Genera el informe por programa, periodo, responsable o espacio académico. El Word relaciona las evidencias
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
        <div className="mt-6 grid gap-4 md:grid-cols-4">
          <MetricCard label="Registros" value={dashboard?.kpis.records_count ?? 0} />
          <MetricCard label="Programas" value={dashboard?.kpis.programs_count ?? 0} />
          <MetricCard label="Espacios" value={dashboard?.kpis.subjects_count ?? 0} />
          <MetricCard label="Evidencias" value={dashboard?.kpis.evidence_count ?? 0} />
        </div>
        <div className="mt-6">
          <DataTable
            emptyText="Aplica filtros o registra información para previsualizar lo que irá al informe."
            headers={["Semestre", "Espacio académico", "Iniciativa", "Responsable", "Descripción"]}
            rows={(dashboard?.records ?? []).slice(0, 8).map((record) => [
              String(record.semester ?? "No aplica"),
              record.subject_name || record.program_name,
              record.strategy,
              record.responsible_name,
              record.description,
            ])}
          />
        </div>
      </section>
    </div>
  );
}

/**
 * Renders the reusable Innovation filter form.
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
  dashboard: InnovationDashboard | null;
  filters: FilterFormState;
  options: InnovationFilterOptions;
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
        <Rocket aria-hidden="true" className="h-4 w-4 text-[var(--brand-accent)]" />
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
      <OptionSelect label="Programa" options={options.programs} placeholder="Todos los programas" required={false} value={filters.program_id} onChange={(value) => updateFilter("program_id", value)} />
      <OptionSelect label="Espacio académico" options={options.subjects} placeholder="Todos los espacios" required={false} value={filters.subject_id} onChange={(value) => updateFilter("subject_id", value)} />
      <OptionSelect label="Grupo" options={scopedGroups} placeholder="Todos los grupos" required={false} value={filters.group_id} onChange={(value) => updateFilter("group_id", value)} />
      <OptionSelect label="Responsable" options={options.responsibles} placeholder="Todos los responsables" required={false} value={filters.responsible_id} onChange={(value) => updateFilter("responsible_id", value)} />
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
      <div className="grid min-h-32 place-items-center rounded-md border border-dashed border-[var(--border-strong)] bg-[var(--surface-muted)] px-4 py-5 text-center">
        <FileUp aria-hidden="true" className="mx-auto h-8 w-8 text-[var(--brand-accent)]" />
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
function OptionSelect({ label, options, value, onChange, placeholder, required = true }: { label: string; options: InnovationFilterOption[]; value: string; onChange: (value: string) => void; placeholder: string; required?: boolean }) {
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
 * Displays an empty-state message.
 */
function EmptyState({ text }: { text: string }) {
  return (
    <div className="grid min-h-28 place-items-center rounded-md border border-dashed border-[var(--border-strong)] bg-[var(--surface-muted)] px-4 text-center text-sm text-[var(--text-muted)]">
      {text}
    </div>
  );
}

/**
 * Displays the module loading state.
 */
function LoadingPanel() {
  return (
    <section className="panel grid min-h-72 place-items-center">
      <div className="text-center">
        <Loader2 aria-hidden="true" className="mx-auto h-8 w-8 animate-spin text-[var(--brand-accent)]" />
        <p className="mt-3 text-sm text-[var(--text-muted)]">Cargando módulo de emprendimiento e innovación...</p>
      </div>
    </section>
  );
}

/**
 * Converts form filters to the backend query payload.
 */
function toDashboardFilters(filters: FilterFormState): InnovationDashboardFilters {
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
    responsible_id: toOptionalNumber(filters.responsible_id),
  };
}

function getScopedGroupOptions(groups: InnovationFilterOption[], filters: FilterFormState): InnovationFilterOption[] {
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
 * Builds year options from available groups, current year, and loaded dashboard rows.
 */
function buildYearSelectOptions(
  options: InnovationFilterOptions,
  dashboard: InnovationDashboard | null,
  includeEditableYears: boolean,
): Array<{ value: string; label: string }> {
  const currentYear = new Date().getFullYear();
  const years = new Set<number>();
  options.groups.forEach((group) => {
    if (group.year) {
      years.add(Number(group.year));
    }
  });
  dashboard?.records.forEach((record) => years.add(Number(record.year)));
  if (includeEditableYears) {
    for (let year = currentYear - 1; year <= currentYear + 3; year += 1) {
      years.add(year);
    }
  }
  if (!years.size) {
    years.add(currentYear);
  }
  return Array.from(years)
    .sort((left, right) => right - left)
    .map((year) => ({ value: String(year), label: String(year) }));
}

/**
 * Builds period options from available groups plus institutional defaults.
 */
function buildPeriodSelectOptions(options: InnovationFilterOptions): Array<{ value: string; label: string }> {
  const periods = new Set<number>([1, 2, 3, 4]);
  options.groups.forEach((group) => {
    if (group.period) {
      periods.add(Number(group.period));
    }
  });
  return Array.from(periods)
    .sort((left, right) => left - right)
    .map((period) => ({ value: String(period), label: `Periodo ${period}` }));
}

/**
 * Formats a backend option with useful academic context.
 */
function formatOptionLabel(option: InnovationFilterOption): string {
  const details = [
    option.subject_name,
    option.program_name,
    option.teacher_name,
    option.year && option.period ? `${option.year}-${option.period}` : null,
  ].filter(Boolean);
  return details.length ? `${option.name} · ${details.join(" · ")}` : option.name;
}

/**
 * Parses an optional numeric form value.
 */
function toOptionalNumber(value: string): number | undefined {
  if (!value) {
    return undefined;
  }
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : undefined;
}

/**
 * Parses and validates a required numeric range.
 */
function requiredRangeNumber(value: string, min: number, max: number, message: string): number {
  const parsed = Number(value);
  if (!Number.isFinite(parsed) || parsed < min || parsed > max) {
    throw new Error(message);
  }
  return parsed;
}

/**
 * Parses and validates a required numeric identifier.
 */
function requiredNumber(value: string, message: string): number {
  const parsed = Number(value);
  if (!Number.isFinite(parsed) || parsed <= 0) {
    throw new Error(message);
  }
  return parsed;
}

/**
 * Validates required text after trimming whitespace.
 */
function requiredText(value: string, message: string): string {
  const trimmed = value.trim();
  if (!trimmed) {
    throw new Error(message);
  }
  return trimmed;
}

/**
 * Returns trimmed text or null when the field is empty.
 */
function optionalText(value: string): string | null {
  const trimmed = value.trim();
  return trimmed ? trimmed : null;
}

/**
 * Formats a numeric dashboard value as a percentage.
 */
function formatPercent(value: number): string {
  return Number(value).toLocaleString("es-CO", { maximumFractionDigits: 1 }) + "%";
}

/**
 * Extracts a readable error message from unknown request errors.
 */
function getMessage(error: unknown): string {
  return error instanceof Error ? error.message : "No fue posible completar la solicitud.";
}
