import {
  CheckCircle2,
  ChevronRight,
  Download,
  Edit3,
  FileSpreadsheet,
  Loader2,
  Power,
  RefreshCw,
  Upload,
} from "lucide-react";
import { FormEvent, type ReactNode, useEffect, useMemo, useState } from "react";

import { ApiError, authenticatedFormDataRequest, authenticatedRequest } from "../../lib/api-client";

type CatalogRow = Record<string, unknown> & { id: number; active?: boolean };
type Catalog = Record<string, CatalogRow[]>;
type AdminTab = "explorer" | "create" | "import";
type EntityType =
  | "departments"
  | "programs"
  | "study_plans"
  | "areas"
  | "subjects"
  | "curriculum_terms"
  | "academic_periods"
  | "cohorts"
  | "term_offerings"
  | "subject_offerings"
  | "groups"
  | "student_programs"
  | "enrollments";

type FieldDefinition = {
  name: string;
  label: string;
  type?: "date" | "email" | "number" | "select" | "textarea" | "text";
  options?: Array<{ label: string; value: string }>;
  placeholder?: string;
  required?: boolean;
};

type EntityDefinition = {
  type: EntityType;
  title: string;
  description: string;
  catalogKey: string;
  display: string[];
  fields: (catalog: Catalog) => FieldDefinition[];
};

type SelectionState = {
  headquarterId: string;
  divisionId: string;
  facultyId: string;
  programId: string;
  studyPlanId: string;
  termId: string;
  subjectId: string;
  subjectOfferingId: string;
  groupId: string;
};

type HierarchyLevel = {
  key: keyof SelectionState;
  title: string;
  entityType: EntityType | null;
  rows: CatalogRow[];
  selectedId: string;
  label: (row: CatalogRow) => string;
  detail?: (row: CatalogRow) => string;
};

const PAGE_SIZE = 8;

const EMPTY_SELECTION: SelectionState = {
  headquarterId: "",
  divisionId: "",
  facultyId: "",
  programId: "",
  studyPlanId: "",
  termId: "",
  subjectId: "",
  subjectOfferingId: "",
  groupId: "",
};

const ENTITY_DEFINITIONS: Record<EntityType, EntityDefinition> = {
  departments: {
    type: "departments", title: "Facultad o dependencia", catalogKey: "departments",
    description: "Crea la facultad dentro de su sede y división padre.", display: ["name", "code", "parent_name"],
    fields: (catalog) => [
      textField("name", "Nombre", "Ej. Facultad de Ingeniería de Sistemas"), textField("code", "Código", "Ej. FIS"),
      { ...textField("email", "Correo", "facultad.demo@example.edu"), type: "email" },
      selectField("headquarter_id", "Sede o seccional", catalog.headquarters),
      selectField("process_id", "Proceso institucional", catalog.processes),
      selectField("department_type_id", "Tipo de dependencia", catalog.department_types),
      selectField("department_parent", "División padre", catalog.departments, false),
    ],
  },
  programs: {
    type: "programs", title: "Programa académico", catalogKey: "programs",
    description: "Relaciona el programa con su facultad, nivel y modalidad.", display: ["name", "faculty_name", "snies_code"],
    fields: (catalog) => [
      textField("name", "Nombre", "Ej. Ingeniería de Sistemas"),
      selectField("faculty_id", "Facultad", catalog.departments), numberField("snies_code", "Código SNIES"),
      staticSelect("academic_level", "Nivel académico", ["Pregrado", "Posgrado"]),
      selectField("formation_level_id", "Nivel de formación", catalog.formation_levels),
      selectField("modality_id", "Modalidad", catalog.modalities),
      staticSelect("recognition", "Reconocimiento", ["Registro calificado", "Acreditación de alta calidad", "n/a"]),
    ],
  },
  study_plans: {
    type: "study_plans", title: "Plan de estudios", catalogKey: "study_plans",
    description: "Al crearlo se generan automáticamente todos sus semestres.", display: ["name", "program_name", "semesters"],
    fields: (catalog) => [
      textField("name", "Nombre o versión", "Ej. Plan 2026-1"), selectField("program_id", "Programa", catalog.programs),
      numberField("credits", "Créditos totales"), numberField("subjects", "Cantidad de espacios"),
      numberField("semesters", "Cantidad de semestres"), numberField("creation_year", "Año de creación"),
      textareaField("entry_profile", "Perfil de ingreso", "Describe las competencias, conocimientos, habilidades y condiciones esperadas en los estudiantes que ingresan a este plan.", false),
    ],
  },
  areas: {
    type: "areas", title: "Área académica", catalogKey: "areas",
    description: "Agrupa espacios académicos dentro de una versión del plan.", display: ["name", "study_plan_name", "program_name"],
    fields: (catalog) => [textField("name", "Nombre", "Ej. Formación disciplinar"), selectField("study_plan_id", "Plan de estudios", catalog.study_plans)],
  },
  subjects: {
    type: "subjects", title: "Espacio académico", catalogKey: "subjects",
    description: "Ubica el espacio en el área y semestre exactos del mismo plan.", display: ["name", "program_name", "curriculum_term_name"],
    fields: (catalog) => [
      textField("name", "Nombre", "Ej. Programación Orientada a Objetos"), selectField("area_id", "Área", catalog.areas),
      selectField("curriculum_term_id", "Semestre del plan", catalog.curriculum_terms), numberField("credits", "Créditos"),
      numberField("hours_aw", "Horas acompañadas"), numberField("hours_iw", "Horas independientes"),
      staticSelect("subject_type", "Tipo", ["Teórica", "Práctica", "Teórico – Práctica"]),
      selectField("subject_modality", "Modalidad", catalog.modalities),
      staticSelect("subject_component", "Componente", ["Obligatoria", "Flexible", "Optativa"]),
    ],
  },
  curriculum_terms: {
    type: "curriculum_terms", title: "Semestre del plan", catalogKey: "curriculum_terms",
    description: "Edita el nombre del semestre dentro del plan de estudios seleccionado.", display: ["name", "study_plan_name", "program_name"],
    fields: (catalog) => [selectField("study_plan_id", "Plan de estudios", catalog.study_plans), numberField("term_number", "Número"), textField("name", "Nombre", "Ej. Semestre 1")],
  },
  academic_periods: {
    type: "academic_periods", title: "Periodo académico", catalogKey: "academic_periods",
    description: "Define el periodo institucional usado por cohortes, grupos y reportes.", display: ["name", "year", "period"],
    fields: () => [numberField("year", "Año"), numberField("period", "Periodo"), textField("name", "Nombre", "Ej. 2026-1"),
      { name: "starts_on", label: "Fecha inicial", type: "date" }, { name: "ends_on", label: "Fecha final", type: "date" }],
  },
  cohorts: {
    type: "cohorts", title: "Cohorte", catalogKey: "cohorts",
    description: "Representa una generación de estudiantes vinculada a un programa y plan.", display: ["code", "program_name", "admission_period_name"],
    fields: (catalog) => [selectField("program_id", "Programa", catalog.programs), selectField("study_plan_id", "Plan de estudios", catalog.study_plans),
      selectField("admission_period_id", "Periodo de ingreso", catalog.academic_periods, false), textField("code", "Código", "Ej. SIS-2026-1"),
      { ...textField("name", "Nombre descriptivo", "Ej. Cohorte Ingeniería de Sistemas 2026-1"), required: false }],
  },
  term_offerings: {
    type: "term_offerings", title: "Semestre activo por cohorte", catalogKey: "term_offerings",
    description: "Activa un semestre para una cohorte y ofrece automáticamente sus espacios.", display: ["academic_period_name", "program_name", "cohort_code", "curriculum_term_name"],
    fields: (catalog) => [selectField("cohort_id", "Cohorte", catalog.cohorts), selectField("curriculum_term_id", "Semestre", catalog.curriculum_terms),
      selectField("academic_period_id", "Periodo académico", catalog.academic_periods)],
  },
  subject_offerings: {
    type: "subject_offerings", title: "Espacio ofertado", catalogKey: "subject_offerings",
    description: "Vincula un espacio académico activo a un semestre activo por cohorte.", display: ["academic_period_name", "program_name", "subject_name"],
    fields: (catalog) => [selectField("cohort_term_offering_id", "Semestre activo por cohorte", catalog.term_offerings), selectField("subject_id", "Espacio académico", catalog.subjects)],
  },
  groups: {
    type: "groups", title: "Grupo y docente", catalogKey: "groups",
    description: "Crea el grupo sobre un espacio ofertado y asigna su docente.", display: ["program_name", "subject_name", "name", "teacher_name"],
    fields: (catalog) => [selectField("subject_offering_id", "Espacio ofertado", catalog.subject_offerings), textField("name", "Nombre del grupo", "Ej. A"),
      selectField("teacher_id", "Docente", catalog.teachers)],
  },
  student_programs: {
    type: "student_programs", title: "Estudiante en programa", catalogKey: "student_programs",
    description: "Asigna el estudiante a su programa, plan y cohorte antes de matricular grupos.", display: ["student_name", "program_name", "cohort_code", "status"],
    fields: (catalog) => [selectField("student_id", "Estudiante", catalog.students), selectField("cohort_id", "Cohorte", catalog.cohorts),
      staticSelect("status", "Estado", ["active", "deferred", "graduated", "withdrawn"])],
  },
  enrollments: {
    type: "enrollments", title: "Matrícula en grupo", catalogKey: "enrollments",
    description: "Matricula únicamente estudiantes pertenecientes a la misma cohorte del grupo.", display: ["student_name", "group_name", "subject_name"],
    fields: (catalog) => [selectField("group_id", "Grupo", catalog.groups), selectField("student_id", "Estudiante", catalog.students)],
  },
};

/** Renders academic hierarchy, offerings, and CSV administration workflows. */
export function AcademicAdministration() {
  const [catalog, setCatalog] = useState<Catalog>({});
  const [activeTab, setActiveTab] = useState<AdminTab>("explorer");
  const [selectedCreateType, setSelectedCreateType] = useState<EntityType>("programs");
  const [editingRow, setEditingRow] = useState<CatalogRow | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function loadCatalog(): Promise<void> {
    setBusy(true);
    setError("");
    try {
      setCatalog(await authenticatedRequest<Catalog>("/admin/academic-structure"));
    } catch (caught) {
      setError(readError(caught));
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => { void loadCatalog(); }, []);

  async function createEntity(entityType: EntityType, data: Record<string, string>): Promise<void> {
    setBusy(true); setMessage(""); setError("");
    try {
      await authenticatedRequest(`/admin/academic/${entityType}`, { method: "POST", body: JSON.stringify({ data }) });
      setMessage("Registro académico creado correctamente.");
      await loadCatalog();
    } catch (caught) { setError(readError(caught)); setBusy(false); }
  }

  async function updateEntity(entityType: EntityType, row: CatalogRow, data: Record<string, string>): Promise<void> {
    setBusy(true); setMessage(""); setError("");
    try {
      await authenticatedRequest(`/admin/academic/${entityType}/${row.id}`, {
        method: "PUT",
        body: JSON.stringify({ data: { ...data, active: row.active !== false } }),
      });
      setMessage("Registro académico actualizado correctamente.");
      setEditingRow(null);
      await loadCatalog();
    } catch (caught) { setError(readError(caught)); setBusy(false); }
  }

  async function toggleEntity(entityType: EntityType, row: CatalogRow): Promise<void> {
    setBusy(true); setMessage(""); setError("");
    try {
      await authenticatedRequest(`/admin/academic/${entityType}/${row.id}/status`, {
        method: "PUT", body: JSON.stringify({ active: row.active === false }),
      });
      setMessage(row.active === false ? "Registro activado." : "Registro desactivado sin eliminar su historial.");
      await loadCatalog();
    } catch (caught) { setError(readError(caught)); setBusy(false); }
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center gap-2">
        <button className={`tab-button ${activeTab === "explorer" ? "tab-button-active" : ""}`} type="button" onClick={() => setActiveTab("explorer")}>Explorar estructura</button>
        <button className={`tab-button ${activeTab === "create" ? "tab-button-active" : ""}`} type="button" onClick={() => setActiveTab("create")}>Crear registro</button>
        <button className={`tab-button ${activeTab === "import" ? "tab-button-active" : ""}`} type="button" onClick={() => setActiveTab("import")}>Importar CSV</button>
        <button className="icon-button ml-auto" disabled={busy} type="button" title="Actualizar estructura" onClick={() => void loadCatalog()}>{busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <RefreshCw className="h-4 w-4" />}</button>
      </div>
      {message ? <p className="rounded-md border border-emerald-300 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{message}</p> : null}
      {error ? <p className="rounded-md border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-800">{error}</p> : null}

      {activeTab === "explorer" ? (
        <AcademicHierarchyExplorer
          busy={busy}
          catalog={catalog}
          onCreateType={(entityType) => { setEditingRow(null); setSelectedCreateType(entityType); setActiveTab("create"); }}
          onEdit={(entityType, row) => { setSelectedCreateType(entityType); setEditingRow(row); setActiveTab("create"); }}
          onToggle={toggleEntity}
        />
      ) : null}
      {activeTab === "create" ? (
        <section className="grid gap-5 xl:grid-cols-[20rem_minmax(0,1fr)]">
          <EntitySelector selected={selectedCreateType} onChange={(entityType) => { setSelectedCreateType(entityType); setEditingRow(null); }} />
          <AcademicEntityForm
            busy={busy}
            catalog={catalog}
            definition={ENTITY_DEFINITIONS[selectedCreateType]}
            editingRow={editingRow}
            onCancelEdit={() => setEditingRow(null)}
            onCreate={createEntity}
            onUpdate={updateEntity}
          />
        </section>
      ) : null}
      {activeTab === "import" ? <CsvImportPanel busy={busy} onBusy={setBusy} onError={setError} onMessage={setMessage} onRefresh={loadCatalog} /> : null}
    </div>
  );
}

/** Shows the academic structure as a progressive institutional tree. */
function AcademicHierarchyExplorer({
  busy,
  catalog,
  onCreateType,
  onEdit,
  onToggle,
}: {
  busy: boolean;
  catalog: Catalog;
  onCreateType: (entityType: EntityType) => void;
  onEdit: (entityType: EntityType, row: CatalogRow) => void;
  onToggle: (entityType: EntityType, row: CatalogRow) => Promise<void>;
}) {
  const [selection, setSelection] = useState<SelectionState>(EMPTY_SELECTION);
  const [activeLevelIndex, setActiveLevelIndex] = useState(0);
  const levels = useMemo(() => buildHierarchyLevels(catalog, selection), [catalog, selection]);
  const activeLevel = levels[activeLevelIndex] ?? levels[0];
  const selectedGroup = findById(catalog.groups, selection.groupId);
  const groupStudents = selection.groupId
    ? (catalog.enrollments ?? []).filter((row) => String(row.group_id) === selection.groupId)
    : [];

  function selectLevel(key: keyof SelectionState, value: string): void {
    setSelection((current) => resetChildren({ ...current, [key]: value }, key));
    setActiveLevelIndex((current) => Math.min(current + 1, levels.length - 1));
  }

  return (
    <div className="space-y-5">
      <section className="panel">
        <div className="flex flex-col gap-2 md:flex-row md:items-start md:justify-between">
          <div>
            <h2 className="panel-title">Estructura académica jerárquica</h2>
          <p className="mt-2 max-w-4xl text-sm leading-6 text-[var(--text-muted)]">
              Usa los botones de nivel para moverte por la jerarquía. La tabla inferior solo cambia la cantidad de
              registros visibles dentro del nivel seleccionado.
            </p>
          </div>
          <button className="secondary-button px-4" type="button" onClick={() => { setSelection(EMPTY_SELECTION); setActiveLevelIndex(0); }}>
            Limpiar selección
          </button>
        </div>
        <HierarchyBreadcrumb levels={levels} />
      </section>

      <HierarchyLevelCard
        busy={busy}
        level={activeLevel}
        levelNumber={activeLevelIndex + 1}
        onBack={() => setActiveLevelIndex((current) => Math.max(0, current - 1))}
        onCreateType={onCreateType}
        onEdit={onEdit}
        onNext={() => setActiveLevelIndex((current) => Math.min(levels.length - 1, current + 1))}
        onSelect={(value) => selectLevel(activeLevel.key, value)}
        onToggle={onToggle}
        totalLevels={levels.length}
      />

      <section className="panel">
        <h2 className="panel-title">Docente y estudiantes matriculados</h2>
        {selectedGroup ? (
          <div className="mt-4 grid gap-4 lg:grid-cols-[22rem_1fr]">
            <div className="rounded-md border border-[var(--border-soft)] p-4">
              <p className="text-sm font-semibold">Grupo {String(selectedGroup.name ?? "")}</p>
              <p className="mt-1 text-sm text-[var(--text-muted)]">{String(selectedGroup.subject_name ?? "Espacio académico")}</p>
              <dl className="mt-4 space-y-2 text-sm">
                <DetailRow label="Docente" value={selectedGroup.teacher_name} />
                <DetailRow label="Periodo" value={`${selectedGroup.year ?? ""}-${selectedGroup.period ?? ""}`} />
                <DetailRow label="Programa" value={selectedGroup.program_name} />
                <DetailRow label="Estado" value={statusLabel(selectedGroup)} />
              </dl>
            </div>
            <PaginatedRows
              columns={["Estudiante", "Correo", "Estado", "Acciones"]}
              rows={groupStudents}
              rowKey={(row) => row.id}
              renderRow={(row) => [
                String(row.student_name ?? "—"),
                String(row.student_email ?? "Sin correo"),
                <StatusPill row={row} />,
                <div className="flex justify-end gap-2">
                  <button className="icon-button" type="button" title="Editar matrícula" onClick={() => onEdit("enrollments", row)}>
                    <Edit3 className="h-4 w-4" />
                  </button>
                  <button className="icon-button" disabled={busy} type="button" title={row.active === false ? "Activar matrícula" : "Desactivar matrícula"} onClick={() => void onToggle("enrollments", row)}>
                    <Power className="h-4 w-4" />
                  </button>
                </div>,
              ]}
            />
          </div>
        ) : (
          <p className="mt-3 text-sm text-[var(--text-muted)]">Selecciona un grupo para ver el docente y sus estudiantes matriculados.</p>
        )}
      </section>
    </div>
  );
}

/** Renders one selectable hierarchy level with local pagination. */
function HierarchyLevelCard({
  busy,
  level,
  levelNumber,
  onBack,
  onCreateType,
  onEdit,
  onNext,
  onSelect,
  onToggle,
  totalLevels,
}: {
  busy: boolean;
  level: HierarchyLevel;
  levelNumber: number;
  onBack: () => void;
  onCreateType: (entityType: EntityType) => void;
  onEdit: (entityType: EntityType, row: CatalogRow) => void;
  onNext: () => void;
  onSelect: (value: string) => void;
  onToggle: (entityType: EntityType, row: CatalogRow) => Promise<void>;
  totalLevels: number;
}) {
  const [page, setPage] = useState(1);
  const totalPages = Math.max(1, Math.ceil(level.rows.length / PAGE_SIZE));
  const currentPage = Math.min(page, totalPages);
  const visibleRows = level.rows.slice((currentPage - 1) * PAGE_SIZE, currentPage * PAGE_SIZE);

  useEffect(() => { setPage(1); }, [level.rows, level.selectedId]);

  return (
    <section className="rounded-md border border-[var(--border-soft)] bg-[var(--surface)] shadow-sm">
      <div className="flex items-start justify-between gap-3 border-b border-[var(--border-soft)] px-4 py-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wide text-[var(--brand-info)]">Nivel {levelNumber} de {totalLevels}</p>
          <h3 className="mt-1 font-semibold">{level.title}</h3>
          <p className="mt-1 text-sm text-[var(--text-muted)]">{level.rows.length} registro(s)</p>
        </div>
        <div className="flex flex-wrap justify-end gap-2">
          <button className="secondary-button min-h-9 px-3 text-xs" disabled={levelNumber <= 1} type="button" onClick={onBack}>
            Nivel anterior
          </button>
          <button className="secondary-button min-h-9 px-3 text-xs" disabled={levelNumber >= totalLevels} type="button" onClick={onNext}>
            Nivel siguiente
          </button>
          {level.entityType ? (
            <button className="secondary-button min-h-9 px-3 text-xs" type="button" onClick={() => onCreateType(level.entityType!)}>
              Crear
            </button>
          ) : null}
        </div>
      </div>
      <div className="divide-y divide-[var(--border-soft)]">
        {visibleRows.length ? visibleRows.map((row) => {
          const selected = String(row.id) === level.selectedId;
          const inactive = row.active === false;
          return (
            <div className={`grid gap-3 px-4 py-3 md:grid-cols-[1fr_auto] ${selected ? "bg-[var(--surface-muted)]" : ""} ${inactive ? "opacity-65" : ""}`} key={row.id}>
              <button className="min-w-0 text-left" type="button" onClick={() => onSelect(String(row.id))}>
                <span className="flex items-center gap-2 text-sm font-semibold">
                  {level.label(row)}
                  {selected ? <span className="status-pill">Seleccionado</span> : null}
                  <StatusPill row={row} />
                </span>
                {level.detail ? <span className="mt-1 block text-xs text-[var(--text-muted)]">{level.detail(row)}</span> : null}
              </button>
              <div className="flex items-center justify-end gap-2">
                {level.entityType ? (
                  <button className="icon-button" type="button" title="Editar registro" onClick={() => onEdit(level.entityType!, row)}>
                    <Edit3 className="h-4 w-4" />
                  </button>
                ) : null}
                {level.entityType ? (
                  <button className="icon-button" disabled={busy} type="button" title={row.active === false ? "Activar" : "Desactivar"} onClick={() => void onToggle(level.entityType!, row)}>
                    <Power className="h-4 w-4" />
                  </button>
                ) : null}
                <ChevronRight className="h-4 w-4 text-[var(--text-muted)]" />
              </div>
            </div>
          );
        }) : <p className="px-4 py-5 text-sm text-[var(--text-muted)]">No hay registros para la selección actual.</p>}
      </div>
      {level.rows.length > PAGE_SIZE ? (
        <PaginationControls currentPage={currentPage} totalPages={totalPages} onPageChange={setPage} />
      ) : null}
    </section>
  );
}

/** Displays the current selection path using indentation-friendly breadcrumbs. */
function HierarchyBreadcrumb({ levels }: { levels: HierarchyLevel[] }) {
  const selectedLevels = levels.filter((level) => level.selectedId);
  return (
    <div className="mt-5 rounded-md border border-[var(--border-soft)] bg-[var(--surface-muted)] p-4 font-mono text-xs leading-6">
      {selectedLevels.length ? selectedLevels.map((level, index) => {
        const row = findById(level.rows, level.selectedId);
        return (
          <p key={level.key} style={{ paddingLeft: `${index * 1.25}rem` }}>
            {index > 0 ? "└── " : ""}{level.title}: {row ? level.label(row) : "Seleccionado"}
          </p>
        );
      }) : <p>Selecciona una sede para iniciar la navegación.</p>}
    </div>
  );
}

/** Renders local table pagination controls. */
function PaginationControls({ currentPage, totalPages, onPageChange }: { currentPage: number; totalPages: number; onPageChange: (page: number) => void }) {
  return (
    <div className="flex items-center justify-between border-t border-[var(--border-soft)] px-4 py-3 text-sm">
      <span className="text-[var(--text-muted)]">Bloque de registros {currentPage} de {totalPages}</span>
      <div className="flex gap-2">
        <button className="secondary-button min-h-9 px-3 text-xs" disabled={currentPage <= 1} type="button" onClick={() => onPageChange(currentPage - 1)}>Registros anteriores</button>
        <button className="secondary-button min-h-9 px-3 text-xs" disabled={currentPage >= totalPages} type="button" onClick={() => onPageChange(currentPage + 1)}>Registros siguientes</button>
      </div>
    </div>
  );
}

/** Renders a compact paginated table for child rows such as enrollments. */
function PaginatedRows({
  columns,
  rows,
  rowKey,
  renderRow,
}: {
  columns: string[];
  rows: CatalogRow[];
  rowKey: (row: CatalogRow) => unknown;
  renderRow: (row: CatalogRow) => ReactNode[];
}) {
  const [page, setPage] = useState(1);
  const totalPages = Math.max(1, Math.ceil(rows.length / PAGE_SIZE));
  const currentPage = Math.min(page, totalPages);
  const visibleRows = rows.slice((currentPage - 1) * PAGE_SIZE, currentPage * PAGE_SIZE);

  useEffect(() => { setPage(1); }, [rows]);

  return (
    <div className="overflow-x-auto rounded-md border border-[var(--border-soft)]">
      <table className="min-w-full text-sm">
        <thead className="bg-[var(--brand-primary)] text-left text-white">
          <tr>{columns.map((column) => <th className="px-3 py-3" key={column}>{column}</th>)}</tr>
        </thead>
        <tbody className="divide-y divide-[var(--border-soft)]">
          {visibleRows.length ? visibleRows.map((row) => (
            <tr className={row.active === false ? "opacity-65" : ""} key={String(rowKey(row))}>{renderRow(row).map((value, index) => <td className="px-3 py-3" key={index}>{value ?? "—"}</td>)}</tr>
          )) : <tr><td className="px-3 py-5 text-[var(--text-muted)]" colSpan={columns.length}>No hay registros.</td></tr>}
        </tbody>
      </table>
      {rows.length > PAGE_SIZE ? <PaginationControls currentPage={currentPage} totalPages={totalPages} onPageChange={setPage} /> : null}
    </div>
  );
}

/** Renders the selector for creating one entity type at a time. */
function EntitySelector({ selected, onChange }: { selected: EntityType; onChange: (value: EntityType) => void }) {
  return (
    <aside className="rounded-md border border-[var(--border-soft)] bg-[var(--surface)] p-4 shadow-sm">
      <h3 className="font-semibold">¿Qué quieres crear?</h3>
      <div className="mt-4 grid gap-2">
        {Object.values(ENTITY_DEFINITIONS).map((definition) => (
          <button className={`tab-button justify-start ${selected === definition.type ? "tab-button-active" : ""}`} key={definition.type} type="button" onClick={() => onChange(definition.type)}>
            {definition.title}
          </button>
        ))}
      </div>
    </aside>
  );
}

/** Renders the creation form for the selected academic entity. */
function AcademicEntityForm({ busy, catalog, definition, editingRow, onCancelEdit, onCreate, onUpdate }: {
  busy: boolean; catalog: Catalog; definition: EntityDefinition;
  onCreate: (entityType: EntityType, data: Record<string, string>) => Promise<void>;
  editingRow?: CatalogRow | null;
  onCancelEdit?: () => void;
  onUpdate?: (entityType: EntityType, row: CatalogRow, data: Record<string, string>) => Promise<void>;
}) {
  const fields = useMemo(() => definition.fields(catalog), [catalog, definition]);
  const [values, setValues] = useState<Record<string, string>>({});

  useEffect(() => {
    if (!editingRow) {
      setValues({});
      return;
    }
    setValues(Object.fromEntries(fields.map((field) => [field.name, toFieldValue(editingRow[field.name])])));
  }, [editingRow, fields]);

  async function submit(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    if (editingRow && onUpdate) {
      await onUpdate(definition.type, editingRow, values);
      return;
    }
    await onCreate(definition.type, values);
    setValues({});
  }
  return (
    <form className="rounded-md border border-[var(--border-soft)] bg-[var(--surface)] p-5 shadow-sm" onSubmit={submit}>
      <div className="flex flex-col gap-2 md:flex-row md:items-start md:justify-between">
        <div>
          <h3 className="text-lg font-semibold">{editingRow ? `Editar ${definition.title.toLowerCase()}` : definition.title}</h3>
          <p className="mt-2 text-sm leading-6 text-[var(--text-muted)]">{definition.description}</p>
        </div>
        {editingRow ? (
          <button className="secondary-button px-4" type="button" onClick={onCancelEdit}>
            Cancelar edición
          </button>
        ) : null}
      </div>
      <div className="mt-5 grid gap-4 sm:grid-cols-2">{fields.map((field) => <AcademicField field={field} key={field.name} value={values[field.name] ?? ""} onChange={(value) => setValues((current) => ({ ...current, [field.name]: value }))} />)}</div>
      <button className="primary-button mt-5 w-full md:w-fit md:px-5" disabled={busy} type="submit">
        {editingRow ? "Guardar cambios" : `Crear ${definition.title.toLowerCase()}`}
      </button>
    </form>
  );
}

/** Renders one form input for academic creation forms. */
function AcademicField({ field, value, onChange }: { field: FieldDefinition; value: string; onChange: (value: string) => void }) {
  const fieldClassName = field.type === "textarea" ? "block sm:col-span-2" : "block";
  return <label className={fieldClassName}><span className="form-label">{field.label}{field.required !== false ? <span className="required-mark"> *</span> : null}</span>{field.type === "select" ? <select className="form-input form-select" required={field.required !== false} value={value} onChange={(event) => onChange(event.target.value)}><option value="">Selecciona una opción</option>{field.options?.map((option) => <option key={`${option.value}-${option.label}`} value={option.value}>{option.label}</option>)}</select> : field.type === "textarea" ? <textarea className="form-input min-h-32 resize-y" placeholder={field.placeholder} required={field.required !== false} value={value} onChange={(event) => onChange(event.target.value)} /> : <input className="form-input" min={field.type === "number" ? 0 : undefined} placeholder={field.placeholder} required={field.required !== false} type={field.type ?? "text"} value={value} onChange={(event) => onChange(event.target.value)} />}</label>;
}

function CsvImportPanel({ busy, onBusy, onError, onMessage, onRefresh }: { busy: boolean; onBusy: (value: boolean) => void; onError: (value: string) => void; onMessage: (value: string) => void; onRefresh: () => Promise<void> }) {
  const [entityType, setEntityType] = useState<EntityType>("programs"); const [file, setFile] = useState<File | null>(null); const [validated, setValidated] = useState(false); const [result, setResult] = useState<Record<string, unknown> | null>(null);
  async function send(dryRun: boolean): Promise<void> {
    if (!file) return; onBusy(true); onError(""); onMessage("");
    const data = new FormData(); data.append("file", file);
    try {
      const response = await authenticatedFormDataRequest<Record<string, unknown>>(`/admin/academic-import/${entityType}?dry_run=${dryRun}`, data);
      setResult(response); setValidated(dryRun && response.status === "validated");
      if (!dryRun && response.status === "completed") { onMessage("Importación completada correctamente."); await onRefresh(); }
    } catch (caught) { onError(readError(caught)); setValidated(false); } finally { onBusy(false); }
  }
  function downloadTemplate(): void {
    const headers = ENTITY_DEFINITIONS[entityType].fields({}).map((field) => field.name);
    const blobUrl = URL.createObjectURL(new Blob([`${headers.join(",")}\n`], { type: "text/csv;charset=utf-8" }));
    const anchor = document.createElement("a"); anchor.href = blobUrl; anchor.download = `plantilla-${entityType}.csv`; anchor.click();
    URL.revokeObjectURL(blobUrl);
  }
  return <section className="grid gap-5 xl:grid-cols-[minmax(22rem,0.8fr)_minmax(0,1.4fr)]"><div className="rounded-md border border-[var(--border-soft)] bg-[var(--surface)] p-5 shadow-sm"><FileSpreadsheet className="h-7 w-7 text-[var(--brand-info)]" /><h3 className="mt-3 text-lg font-semibold">Carga masiva CSV</h3><p className="mt-2 text-sm leading-6 text-[var(--text-muted)]">Primero valida el archivo. La importación real solo se habilita cuando todas las filas y relaciones son correctas.</p><label className="mt-5 block"><span className="form-label">Tipo de información *</span><select className="form-input form-select" value={entityType} onChange={(event) => { setEntityType(event.target.value as EntityType); setValidated(false); setResult(null); }}>{Object.values(ENTITY_DEFINITIONS).map((definition) => <option key={definition.type} value={definition.type}>{definition.title}</option>)}</select></label><button className="secondary-button mt-3 w-full px-4" type="button" onClick={downloadTemplate}><Download className="h-4 w-4" />Descargar plantilla CSV</button><label className="mt-4 block"><span className="form-label">Archivo CSV UTF-8 *</span><input className="form-input py-3" accept=".csv,text/csv" type="file" onChange={(event) => { setFile(event.target.files?.[0] ?? null); setValidated(false); setResult(null); }} /></label><div className="mt-5 flex flex-wrap gap-2"><button className="secondary-button px-4" disabled={busy || !file} type="button" onClick={() => void send(true)}><CheckCircle2 className="h-4 w-4" />Validar archivo</button><button className="primary-button px-4" disabled={busy || !validated} type="button" onClick={() => void send(false)}><Upload className="h-4 w-4" />Importar</button></div></div><div className="rounded-md border border-[var(--border-soft)] bg-[var(--surface)] p-5 shadow-sm"><h3 className="font-semibold">Resultado de validación</h3>{result ? <pre className="mt-4 max-h-[32rem] overflow-auto whitespace-pre-wrap rounded-md bg-[var(--surface-muted)] p-4 text-xs leading-6">{JSON.stringify(result, null, 2)}</pre> : <p className="mt-4 text-sm text-[var(--text-muted)]">Selecciona el tipo, carga el CSV y ejecuta la validación.</p>}</div></section>;
}

function buildHierarchyLevels(catalog: Catalog, selection: SelectionState): HierarchyLevel[] {
  const headquarters = catalog.headquarters ?? [];
  const departments = catalog.departments ?? [];
  const departmentById = new Map(departments.map((row) => [String(row.id), row]));
  const divisions = departments.filter((row) => (
    matches(row, "headquarter_id", selection.headquarterId)
    && isAcademicDivisionOrDirection(row, departmentById)
  ));
  const faculties = departments.filter((row) => matches(row, "department_parent", selection.divisionId) && isFaculty(row));
  const programs = (catalog.programs ?? []).filter((row) => matches(row, "faculty_id", selection.facultyId));
  const studyPlans = (catalog.study_plans ?? []).filter((row) => matches(row, "program_id", selection.programId));
  const terms = (catalog.curriculum_terms ?? []).filter((row) => matches(row, "study_plan_id", selection.studyPlanId));
  const subjects = (catalog.subjects ?? []).filter((row) => matches(row, "curriculum_term_id", selection.termId));
  const subjectOfferings = (catalog.subject_offerings ?? []).filter((row) => matches(row, "subject_id", selection.subjectId));
  const groups = (catalog.groups ?? []).filter((row) => matches(row, "subject_offering_id", selection.subjectOfferingId));

  return [
    { key: "headquarterId", title: "Sede", entityType: null, rows: headquarters, selectedId: selection.headquarterId, label: (row) => String(row.name ?? row.id), detail: (row) => String(row.headquarter_type ?? "Sede") },
    { key: "divisionId", title: "División", entityType: "departments", rows: divisions, selectedId: selection.divisionId, label: (row) => String(row.name ?? row.id), detail: (row) => String(row.code ?? row.department_type ?? "División") },
    { key: "facultyId", title: "Facultad", entityType: "departments", rows: faculties, selectedId: selection.facultyId, label: (row) => String(row.name ?? row.id), detail: (row) => String(row.code ?? row.department_type ?? "Facultad") },
    { key: "programId", title: "Programa", entityType: "programs", rows: programs, selectedId: selection.programId, label: (row) => String(row.name ?? row.id), detail: (row) => `${row.formation_level_name ?? "Nivel"} · ${row.modality_name ?? "Modalidad"}` },
    { key: "studyPlanId", title: "Plan de estudios", entityType: "study_plans", rows: studyPlans, selectedId: selection.studyPlanId, label: (row) => String(row.name ?? row.id), detail: (row) => `${row.semesters ?? 0} semestre(s) · ${row.credits ?? 0} crédito(s)` },
    { key: "termId", title: "Semestres", entityType: "curriculum_terms", rows: terms, selectedId: selection.termId, label: (row) => String(row.name ?? `Semestre ${row.term_number ?? row.id}`), detail: (row) => `Número ${row.term_number ?? "—"}` },
    { key: "subjectId", title: "Espacios académicos", entityType: "subjects", rows: subjects, selectedId: selection.subjectId, label: (row) => String(row.name ?? row.subject_name ?? row.id), detail: (row) => `${row.credits ?? 0} crédito(s) · ${row.subject_component ?? "Componente"}` },
    { key: "subjectOfferingId", title: "Espacios ofertados por periodo", entityType: "subject_offerings", rows: subjectOfferings, selectedId: selection.subjectOfferingId, label: (row) => String(row.academic_period_name ?? row.id), detail: (row) => `${row.cohort_code ?? "Cohorte"} · ${row.program_name ?? "Programa"}` },
    { key: "groupId", title: "Grupos por periodo", entityType: "groups", rows: groups, selectedId: selection.groupId, label: (row) => `Grupo ${String(row.name ?? row.id)}`, detail: (row) => `${row.teacher_name ?? "Sin docente"} · ${row.year ?? ""}-${row.period ?? ""}` },
  ];
}

function resetChildren(selection: SelectionState, key: keyof SelectionState): SelectionState {
  const order: Array<keyof SelectionState> = ["headquarterId", "divisionId", "facultyId", "programId", "studyPlanId", "termId", "subjectId", "subjectOfferingId", "groupId"];
  const index = order.indexOf(key);
  return order.slice(index + 1).reduce((current, childKey) => ({ ...current, [childKey]: "" }), selection);
}

function matches(row: CatalogRow, field: string, selectedId: string): boolean {
  if (!selectedId) return false;
  return String(row[field] ?? "") === selectedId;
}

function findById(rows: CatalogRow[] | undefined, id: string): CatalogRow | undefined {
  return rows?.find((row) => String(row.id) === id);
}

function isAcademicDivisionOrDirection(row: CatalogRow, departmentById: Map<string, CatalogRow>): boolean {
  const type = normalize(String(row.department_type ?? ""));
  if (type.includes("division")) {
    return true;
  }
  if (!type.includes("direccion")) {
    return false;
  }
  const parent = departmentById.get(String(row.department_parent ?? ""));
  return normalize(String(parent?.name ?? "")).includes("vicerrectoria academica");
}

function isFaculty(row: CatalogRow): boolean {
  return normalize(String(row.department_type ?? "")).includes("facultad");
}

function DetailRow({ label, value }: { label: string; value: unknown }) {
  return <div className="flex justify-between gap-4"><dt className="text-[var(--text-muted)]">{label}</dt><dd className="text-right font-semibold">{String(value ?? "—")}</dd></div>;
}

function StatusPill({ row }: { row: CatalogRow }) {
  const inactive = row.active === false;
  return <span className={`inline-flex rounded-full px-2.5 py-1 text-xs font-semibold ${inactive ? "bg-slate-200 text-slate-700" : "bg-emerald-100 text-emerald-800"}`}>{inactive ? "Inactivo" : "Activo"}</span>;
}

function statusLabel(row: CatalogRow): string {
  return row.active === false ? "Inactivo" : "Activo";
}

function textField(name: string, label: string, placeholder: string): FieldDefinition { return { name, label, placeholder, required: true, type: "text" }; }
function textareaField(name: string, label: string, placeholder: string, required = true): FieldDefinition { return { name, label, placeholder, required, type: "textarea" }; }
function numberField(name: string, label: string): FieldDefinition { return { name, label, required: true, type: "number" }; }
function staticSelect(name: string, label: string, values: string[]): FieldDefinition { return { name, label, required: true, type: "select", options: values.map((value) => ({ label: value, value })) }; }
function selectField(name: string, label: string, rows: CatalogRow[] = [], required = true): FieldDefinition { return { name, label, required, type: "select", options: rows.filter((row) => row.active !== false).map((row) => ({ value: String(row.id), label: optionLabel(row) })) }; }
function optionLabel(row: CatalogRow): string {
  if (row.subject_name && row.academic_period_name) return `${row.academic_period_name} · ${row.program_name ?? "Programa"} · ${row.subject_name}`;
  if (row.subject_name && row.name) return `${row.program_name ?? "Programa"} · ${row.subject_name} · Grupo ${row.name}`;
  if (row.term_number && row.program_name) return `${row.program_name} · ${row.study_plan_name ?? "Plan"} · ${row.name}`;
  if (row.code && row.program_name) return `${row.program_name} · ${row.code}`;
  if (row.name && row.program_name) return `${row.program_name} · ${row.name}`;
  return String(row.name ?? row.code ?? row.subject_name ?? row.student_name ?? row.teacher_name ?? row.id);
}
function toFieldValue(value: unknown): string {
  if (value === null || value === undefined) {
    return "";
  }
  return String(value);
}
function normalize(value: string): string { return value.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase(); }
function readError(error: unknown): string { return error instanceof ApiError ? error.message : "No fue posible completar la operación."; }
