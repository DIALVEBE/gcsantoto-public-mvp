import {
  BarChart3,
  BookOpenText,
  Download,
  FileUp,
  Globe2,
  Loader2,
  RefreshCw,
  RotateCcw,
  Save,
  UploadCloud,
  X,
} from "lucide-react";
import { FormEvent, useEffect, useMemo, useState } from "react";

import {
  createInternationalizationRecord,
  downloadInternationalizationWordReport,
  getInternationalizationDashboard,
  getInternationalizationFilters,
  listInternationalizationCategories,
  uploadInternationalizationEvidence,
} from "./internationalization-api";
import { EVIDENCE_FILE_SIZE_HELP_TEXT, assertEvidenceFileSize } from "../../lib/evidence";
import { buildNormalizedRoleSet, getNormalizedUserRoles, roleSetIntersects } from "../../lib/roles";
import type { AuthSession } from "../../types/auth";
import type {
  InternationalizationCategory,
  InternationalizationDashboard,
  InternationalizationDashboardFilters,
  InternationalizationFilterOption,
  InternationalizationFilterOptions,
} from "../../types/internationalization";

type InternationalizationPageProps = {
  session: AuthSession;
};

type InternationalizationTab = "dashboard" | "catalog" | "capture" | "reports";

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
  category_id: string;
};

type EntryFormState = {
  year: string;
  period: string;
  group_id: string;
  category_ids: string[];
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
  category_id: "",
};

/**
 * Builds an empty internationalization entry form.
 *
 * @returns Empty entry form state.
 */
function buildDefaultEntryForm(): EntryFormState {
  return {
    year: String(new Date().getFullYear()),
    period: "1",
    group_id: "",
    category_ids: [],
    description: "",
    obtained_results: "",
    support_resource: "",
    high_result: "",
    medium_result: "",
    low_result: "",
  };
}

/**
 * Renders the functional Curriculum Internationalization follow-up module.
 *
 * @param props - Current authenticated session.
 */
export function InternationalizationPage({ session }: InternationalizationPageProps) {
  const [activeTab, setActiveTab] = useState<InternationalizationTab>("dashboard");
  const [filters, setFilters] = useState<FilterFormState>(defaultFilters);
  const [filterOptions, setFilterOptions] = useState<InternationalizationFilterOptions | null>(null);
  const [categories, setCategories] = useState<InternationalizationCategory[]>([]);
  const [dashboard, setDashboard] = useState<InternationalizationDashboard | null>(null);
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
        const [nextFilterOptions, nextCategories, nextDashboard] = await Promise.all([
          getInternationalizationFilters(),
          listInternationalizationCategories(),
          getInternationalizationDashboard(toDashboardFilters(defaultFilters)),
        ]);
        if (!isMounted) {
          return;
        }
        setFilterOptions(nextFilterOptions);
        setCategories(nextCategories);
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
      const [nextFilterOptions, nextCategories, nextDashboard] = await Promise.all([
        getInternationalizationFilters(),
        listInternationalizationCategories(),
        getInternationalizationDashboard(toDashboardFilters(filters)),
      ]);
      setFilterOptions(nextFilterOptions);
      setCategories(nextCategories);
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
      const nextDashboard = await getInternationalizationDashboard(toDashboardFilters(filters));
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
      const nextDashboard = await getInternationalizationDashboard(toDashboardFilters(defaultFilters));
      setDashboard(nextDashboard);
      setMessage("Filtros limpiados. Se muestra de nuevo la información disponible para tu rol.");
    });
  }

  /**
   * Creates one internationalization record for a teacher group.
   *
   * @param event - Browser form submit event.
   */
  async function handleCreateRecord(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    await runWork(async () => {
      const high = requiredRangeNumber(entryForm.high_result, 0, 100, "El porcentaje alto debe estar entre 0 y 100.");
      const medium = requiredRangeNumber(entryForm.medium_result, 0, 100, "El porcentaje medio debe estar entre 0 y 100.");
      const low = requiredRangeNumber(entryForm.low_result, 0, 100, "El porcentaje bajo debe estar entre 0 y 100.");
      if (high + medium + low > 100) {
        throw new Error("La suma de Alto, Medio y Bajo no puede superar 100%.");
      }

      const created = await createInternationalizationRecord({
        year: requiredRangeNumber(entryForm.year, 2000, 2100, "Selecciona un año académico válido."),
        period: requiredRangeNumber(entryForm.period, 1, 4, "Selecciona un periodo académico válido."),
        program_id: null,
        group_id: requiredNumber(entryForm.group_id, "Selecciona el grupo académico."),
        category_ids: requiredNumberList(entryForm.category_ids, "Selecciona al menos una categoría de internacionalización."),
        description: requiredText(entryForm.description, "Describe la acción de internacionalización realizada."),
        obtained_results: optionalText(entryForm.obtained_results),
        support_resource: optionalText(entryForm.support_resource),
        high_result: high,
        medium_result: medium,
        low_result: low,
        evidence: optionalText(entryForm.support_resource),
      });
      setLatestRecordIdForEvidence(created.id);
      setEntryForm(buildDefaultEntryForm());
      const nextDashboard = await getInternationalizationDashboard(toDashboardFilters(filters));
      setDashboard(nextDashboard);
      setMessage("Registro de internacionalización guardado. Si ya existía una entrega para ese grupo y periodo, quedó actualizada.");
    });
  }

  /**
   * Uploads the selected evidence file to the latest internationalization record.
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
      const created = await uploadInternationalizationEvidence(latestRecordIdForEvidence, evidenceFile);
      setEvidenceFile(null);
      setMessage(`Evidencia cargada correctamente. ID de evidencia: ${created.id}.`);
      const nextDashboard = await getInternationalizationDashboard(toDashboardFilters(filters));
      setDashboard(nextDashboard);
    });
  }

  /**
   * Downloads the filtered Internationalization report.
   */
  async function handleDownloadReport(): Promise<void> {
    await runWork(async () => {
      const file = await downloadInternationalizationWordReport(toDashboardFilters(filters), includeReportAttachments);
      const url = window.URL.createObjectURL(file.blob);
      const link = document.createElement("a");
      link.href = url;
      link.download =
        file.filename ??
        (includeReportAttachments
          ? "informe-internacionalizacion-curriculo-con-evidencias.zip"
          : "informe-internacionalizacion-curriculo.docx");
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
        <h2 className="panel-title">Internacionalización del Currículo</h2>
        <p className="mt-2 text-sm text-[var(--text-muted)]">Tu rol actual no tiene permisos para consultar este módulo.</p>
      </section>
    );
  }

  return (
    <div className="space-y-5">
      <section className="flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="text-sm font-medium text-[var(--text-muted)]">Módulo 4</p>
          <h1 className="mt-1 text-2xl font-semibold tracking-normal">
            Seguimiento a la Internacionalización del Currículo
          </h1>
          <p className="mt-2 max-w-3xl text-sm leading-6 text-[var(--text-muted)]">
            Registra acciones por grupo y espacio académico, revisa las categorías disponibles y genera reportes
            institucionales con evidencias.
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

      {activeTab === "catalog" ? <CatalogSection categories={categories} /> : null}

      {activeTab === "capture" && canCapture && filterOptions ? (
        <CaptureSection
          categories={categories}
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
 * Displays filters, KPIs, category distribution, and recent records.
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
  dashboard: InternationalizationDashboard | null;
  filters: FilterFormState;
  options: InternationalizationFilterOptions;
  isWorking: boolean;
  setFilters: (filters: FilterFormState) => void;
  onApplyFilters: (event: FormEvent<HTMLFormElement>) => void;
  onResetFilters: () => Promise<void>;
}) {
  const maxCategoryCount = Math.max(...(dashboard?.category_distribution.map((row) => Number(row.total)) ?? [1]), 1);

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
          <MetricCard label="Docentes" value={dashboard?.kpis.teachers_count ?? 0} />
          <MetricCard label="Espacios" value={dashboard?.kpis.subjects_count ?? 0} />
          <MetricCard label="Evidencias" value={dashboard?.kpis.evidence_count ?? 0} />
        </section>

        <section className="panel">
          <div className="flex items-center justify-between">
            <h2 className="panel-title">Categorías reportadas</h2>
            <BarChart3 aria-hidden="true" className="h-4 w-4 text-[var(--brand-accent)]" />
          </div>
          <div className="mt-4 space-y-3">
            {dashboard?.category_distribution.length ? (
              dashboard.category_distribution.slice(0, 10).map((row) => (
                <div className="space-y-1" key={row.category_id}>
                  <div className="flex gap-3 text-sm">
                    <span className="line-clamp-1 font-semibold">{row.category_name}</span>
                    <span className="ml-auto font-semibold">{row.total}</span>
                  </div>
                  <div className="h-2 rounded-full bg-[var(--surface-muted)]">
                    <div
                      className="h-2 rounded-full bg-[var(--brand-info)]"
                      style={{ width: `${Math.max((Number(row.total) / maxCategoryCount) * 100, 4)}%` }}
                    />
                  </div>
                </div>
              ))
            ) : (
              <EmptyState text="Aún no hay registros para los filtros seleccionados." />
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
            emptyText="No hay registros de internacionalización para los filtros actuales."
            headers={["Periodo", "Programa", "Espacio", "Grupo", "Categoría", "Responsable", "Evidencias"]}
            rows={(dashboard?.records ?? []).slice(0, 10).map((record) => [
              `${record.year}-${record.period}`,
              record.program_name,
              record.subject_name || "Sin espacio",
              record.group_name || "Sin grupo",
              record.category_names || record.category_name,
              record.teacher_name,
              String(record.evidence_files_count ?? 0),
            ])}
          />
        </section>
      </div>
    </div>
  );
}

/**
 * Renders the category catalog with detail for teacher review.
 */
function CatalogSection({ categories }: { categories: InternationalizationCategory[] }) {
  const [selectedCategoryId, setSelectedCategoryId] = useState(categories[0]?.id ? String(categories[0].id) : "");
  const selectedCategory = categories.find((category) => String(category.id) === selectedCategoryId) ?? categories[0];

  return (
    <div className="grid gap-4 xl:grid-cols-[360px_1fr]">
      <section className="panel h-fit">
        <h2 className="panel-title">Categorías disponibles</h2>
        <div className="mt-4 space-y-2">
          {categories.map((category) => (
            <button
              className={`w-full rounded-md border px-3 py-3 text-left text-sm font-semibold transition ${
                String(category.id) === String(selectedCategory?.id)
                  ? "border-[var(--brand-info)] bg-[color-mix(in_srgb,var(--brand-info)_12%,transparent)] text-[var(--brand-info)]"
                  : "border-[var(--border-soft)] bg-[var(--surface)] text-[var(--text-primary)] hover:bg-[var(--surface-muted)]"
              }`}
              key={category.id}
              type="button"
              onClick={() => setSelectedCategoryId(String(category.id))}
            >
              {category.name}
            </button>
          ))}
        </div>
      </section>
      <section className="panel">
        {selectedCategory ? <CategoryDetail category={selectedCategory} /> : <EmptyState text="No hay categorías activas." />}
      </section>
    </div>
  );
}

/**
 * Renders record capture and evidence upload panels.
 */
function CaptureSection({
  categories,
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
  categories: InternationalizationCategory[];
  entryForm: EntryFormState;
  evidenceFile: File | null;
  latestRecordIdForEvidence: number | null;
  options: InternationalizationFilterOptions;
  isWorking: boolean;
  setEntryForm: (entryForm: EntryFormState) => void;
  setEvidenceFile: (file: File | null) => void;
  onCreateRecord: (event: FormEvent<HTMLFormElement>) => void;
  onUploadEvidence: (event: FormEvent<HTMLFormElement>) => void;
}) {
  const selectedGroup = options.groups.find((group) => String(group.id) === entryForm.group_id);
  const selectedCategories = categories.filter((category) => entryForm.category_ids.includes(String(category.id)));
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
        <h2 className="panel-title">Registrar acción de internacionalización</h2>
        <p className="mt-2 text-sm leading-6 text-[var(--text-muted)]">
          Diligencia un registro por grupo cuando la acción ocurrió en un espacio académico. Cada docente carga sus
          propias evidencias para sus grupos.
        </p>
        <form className="mt-5 grid gap-4" onSubmit={onCreateRecord}>
          <CheckboxGroup
            label="Categorías aplicadas"
            options={categories.map((category) => ({ id: category.id, name: category.name }))}
            values={entryForm.category_ids}
            onChange={(values) => setEntryForm({ ...entryForm, category_ids: values })}
          />

          {selectedCategories.length ? (
            <details className="rounded-md border border-[var(--border-soft)] bg-[var(--surface-muted)] px-4 py-3">
              <summary className="cursor-pointer text-sm font-semibold text-[var(--text-primary)]">
                {selectedCategories.length} categoría(s) seleccionada(s): {selectedCategories.map((category) => category.name).join(", ")}
              </summary>
              <div className="mt-3 grid gap-3">
                {selectedCategories.map((category) => <CategoryDetail key={category.id} category={category} compact />)}
              </div>
            </details>
          ) : null}

          <OptionSelect
            label="Grupo"
            options={options.groups}
            placeholder="Selecciona el grupo donde se aplicó la acción"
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

          <FormTextarea
            label="Descripción"
            placeholder="Describe la acción realizada: clase espejo, recurso en segunda lengua, contenido internacionalizado, actividad virtual, invitado o ajuste curricular."
            required
            value={entryForm.description}
            onChange={(value) => setEntryForm({ ...entryForm, description: value })}
          />
          <FormTextarea
            label="Resultados obtenidos"
            placeholder="Resume logros, aprendizajes, participación, productos generados, impacto en el grupo o avance del programa."
            value={entryForm.obtained_results}
            onChange={(value) => setEntryForm({ ...entryForm, obtained_results: value })}
          />
          <FormTextarea
            label="Recurso o soporte"
            placeholder="Pega enlace, nombre de archivo, acta, grabación, evidencia LMS, guía, bibliografía internacional o material usado."
            value={entryForm.support_resource}
            onChange={(value) => setEntryForm({ ...entryForm, support_resource: value })}
          />

          <div>
            <div className="grid gap-4 md:grid-cols-3">
              <FormInput
                label="% Alto"
                max="100"
                min="0"
                placeholder="Ejemplo: 45"
                required
                type="number"
                value={entryForm.high_result}
                onChange={(value) => setEntryForm({ ...entryForm, high_result: value })}
              />
              <FormInput
                label="% Medio"
                max="100"
                min="0"
                placeholder="Ejemplo: 40"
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
            Primero guarda el registro. Luego adjunta aquí soportes como actas, grabaciones, capturas, guías,
            bibliografía, presentaciones o productos estudiantiles.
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
              helpText="El archivo se guardará asociado al registro de internacionalización vigente."
              onChange={setEvidenceFile}
            />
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
  dashboard: InternationalizationDashboard | null;
  filters: FilterFormState;
  includeAttachments: boolean;
  options: InternationalizationFilterOptions;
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
              Genera el informe por programa, periodo, categoría o espacio académico. El Word siempre relaciona las
              evidencias entregadas; si marcas adjuntos se descargará un ZIP con los archivos disponibles.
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
            headers={["Semestre", "Espacio académico", "Categoría", "Descripción", "Resultados"]}
            rows={(dashboard?.records ?? []).slice(0, 8).map((record) => [
              String(record.semester ?? "No aplica"),
              record.subject_name || record.program_name,
              record.category_names || record.category_name,
              record.description,
              record.obtained_results || resultText(record.high_result, record.medium_result, record.low_result),
            ])}
          />
        </div>
      </section>
    </div>
  );
}

/**
 * Renders the reusable internationalization filter form.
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
  dashboard: InternationalizationDashboard | null;
  filters: FilterFormState;
  options: InternationalizationFilterOptions;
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
        <Globe2 aria-hidden="true" className="h-4 w-4 text-[var(--brand-accent)]" />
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
      <OptionSelect label="Docente" options={options.teachers} placeholder="Todos los docentes" required={false} value={filters.teacher_id} onChange={(value) => updateFilter("teacher_id", value)} />
      <OptionSelect label="Categoría" options={options.categories} placeholder="Todas las categorías" required={false} value={filters.category_id} onChange={(value) => updateFilter("category_id", value)} />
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
 * Renders category details for review before selection.
 */
function CategoryDetail({ category, compact = false }: { category: InternationalizationCategory; compact?: boolean }) {
  return (
    <div className={`rounded-md border border-[var(--border-soft)] bg-[var(--surface-muted)] ${compact ? "p-4" : "p-5"}`}>
      <div className="flex items-start gap-3">
        <BookOpenText aria-hidden="true" className="mt-1 h-5 w-5 text-[var(--brand-accent)]" />
        <div>
          <h3 className="text-sm font-bold">{category.name}</h3>
          <p className="mt-1 text-xs text-[var(--text-muted)]">{category.code}</p>
        </div>
      </div>
      <div className="mt-4 grid gap-4 text-sm leading-6 text-[var(--text-muted)]">
        <p>{category.description}</p>
        {category.typical_evidence ? (
          <div>
            <p className="font-semibold text-[var(--text-primary)]">Evidencias sugeridas</p>
            <p>{category.typical_evidence}</p>
          </div>
        ) : null}
      </div>
    </div>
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
function OptionSelect({ label, options, value, onChange, placeholder, required = true }: { label: string; options: InternationalizationFilterOption[]; value: string; onChange: (value: string) => void; placeholder: string; required?: boolean }) {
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
 * Renders a multi-select checkbox group for internationalization categories.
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
        <p className="mt-3 text-sm font-semibold">Cargando Internacionalización</p>
      </div>
    </section>
  );
}

/**
 * Converts filter form state into backend query filters.
 */
function toDashboardFilters(filters: FilterFormState): InternationalizationDashboardFilters {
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
    category_id: toOptionalNumber(filters.category_id),
  };
}

function getScopedGroupOptions(groups: InternationalizationFilterOption[], filters: FilterFormState): InternationalizationFilterOption[] {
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
 * Builds selectable academic years from existing data and optional editable range.
 */
function buildYearSelectOptions(
  options: InternationalizationFilterOptions,
  dashboard: InternationalizationDashboard | null,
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
  return Array.from(years).sort((a, b) => b - a).map((year) => ({ value: String(year), label: String(year) }));
}

/**
 * Builds selectable academic periods.
 */
function buildPeriodSelectOptions(options: InternationalizationFilterOptions): Array<{ value: string; label: string }> {
  const periods = new Set<number>([1, 2, 3, 4]);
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
function formatOptionLabel(option: InternationalizationFilterOption): string {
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
 * Formats a percentage for dashboard display.
 */
function formatPercent(value: number): string {
  return `${Number(value || 0).toFixed(0)}%`;
}

/**
 * Returns a readable message from an unknown thrown value.
 */
function getMessage(error: unknown): string {
  if (error instanceof Error) {
    const friendlyMessages: Record<string, string> = {
      "Either group_id or program_id is required.": "Selecciona un grupo o un programa para guardar el registro.",
      "Result percentages must be between 0 and 100.": "Los porcentajes deben estar entre 0 y 100.",
      "Result percentages cannot add up to more than 100.": "La suma de Alto, Medio y Bajo no puede superar 100%.",
      "The teacher is not assigned to this group.": "El docente no está asignado a este grupo.",
      "El docente no está asignado a este grupo.": "El docente no está asignado a este grupo.",
      "El grupo seleccionado está fuera de tu alcance autorizado.": "El grupo seleccionado está fuera de tu alcance autorizado.",
      "El programa seleccionado está fuera de tu alcance autorizado.": "El programa seleccionado está fuera de tu alcance autorizado.",
    };
    return friendlyMessages[error.message] ?? error.message;
  }
  return "No fue posible completar la acción. Intenta nuevamente.";
}
