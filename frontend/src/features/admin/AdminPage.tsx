import { ChevronLeft, ChevronRight, KeyRound, Pencil, Plus, RefreshCw, Save, Search, Shield, UserCheck, UserX, X } from "lucide-react";
import { FormEvent, useCallback, useEffect, useMemo, useState } from "react";

import { ApiError, authenticatedRequest } from "../../lib/api-client";
import { AcademicAdministration } from "./AcademicAdministration";

type Summary = {
  active_users: number;
  inactive_users: number;
  roles: number;
  departments: number;
  programs: number;
  groups: number;
};

type Assignment = {
  assignment_id: number;
  role_id: number;
  role_name: string;
  department_id: number;
  department_name: string;
};

type AdminUser = {
  id: number;
  document_type: string;
  document_number: string;
  email: string;
  name: string;
  active: boolean;
  must_change_password?: boolean;
  last_login_at?: string | null;
  roles?: Assignment[];
};

type Role = { id: number; name: string };
type Department = { id: number; name: string; code: string; headquarter_name: string; department_type: string | null };

const DOCUMENT_TYPES = [
  "Cédula de ciudadanía",
  "Tarjeta de identidad",
  "Pasaporte",
  "Cédula de extranjería",
  "Carné diplomático",
  "Permiso especial de permanencia",
];

const EMPTY_FORM = {
  document_type: DOCUMENT_TYPES[0],
  document_number: "",
  email: "",
  name: "",
  active: true,
};

const PAGE_SIZE_OPTIONS = [25, 50, 100];

/** Renders administrator user, role, and access management workflows. */
export function AdminPage() {
  const [activeSection, setActiveSection] = useState<"users" | "academic">("users");
  const [summary, setSummary] = useState<Summary | null>(null);
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [roles, setRoles] = useState<Role[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [search, setSearch] = useState("");
  const [activeFilter, setActiveFilter] = useState("all");
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(PAGE_SIZE_OPTIONS[0]);
  const [form, setForm] = useState(EMPTY_FORM);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [selectedUserId, setSelectedUserId] = useState<number | null>(null);
  const [isRoleDialogOpen, setIsRoleDialogOpen] = useState(false);
  const [roleId, setRoleId] = useState("");
  const [departmentId, setDepartmentId] = useState("");
  const [departmentSearch, setDepartmentSearch] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const selectedUser = useMemo(
    () => users.find((user) => user.id === selectedUserId) ?? null,
    [selectedUserId, users],
  );
  const pageCount = Math.max(1, Math.ceil(users.length / pageSize));
  const currentPage = Math.min(page, pageCount);
  const firstVisibleUser = users.length ? (currentPage - 1) * pageSize + 1 : 0;
  const lastVisibleUser = Math.min(currentPage * pageSize, users.length);
  const paginatedUsers = useMemo(
    () => users.slice((currentPage - 1) * pageSize, currentPage * pageSize),
    [currentPage, pageSize, users],
  );
  const selectedDepartment = useMemo(
    () => departments.find((department) => department.id === Number(departmentId)) ?? null,
    [departmentId, departments],
  );
  const filteredDepartments = useMemo(() => {
    const query = normalizeSearchTerm(departmentSearch);
    if (!query) return departments;
    return departments.filter((department) => normalizeSearchTerm([
      department.headquarter_name,
      department.name,
      department.code,
      department.department_type ?? "",
    ].join(" ")).includes(query));
  }, [departmentSearch, departments]);
  const visibleDepartments = filteredDepartments.slice(0, 80);
  const selectedAssignmentAlreadyExists = Boolean(
    selectedUser?.roles?.some(
      (assignment) => assignment.role_id === Number(roleId) && assignment.department_id === Number(departmentId),
    ),
  );

  useEffect(() => {
    void loadReferenceData();
  }, []);

  /** Loads dashboard counts and role-assignment catalogs. */
  async function loadReferenceData(): Promise<void> {
    try {
      const [nextSummary, nextRoles, nextDepartments] = await Promise.all([
        authenticatedRequest<Summary>("/admin/summary"),
        authenticatedRequest<Role[]>("/admin/roles"),
        authenticatedRequest<Department[]>("/admin/departments"),
      ]);
      setSummary(nextSummary);
      setRoles(nextRoles);
      setDepartments(nextDepartments);
    } catch (caught) {
      setError(readError(caught));
    }
  }

  /** Loads users using the current search and activation filters. */
  const loadUsers = useCallback(async (): Promise<void> => {
    const params = new URLSearchParams();
    if (search.trim()) params.set("search", search.trim());
    if (activeFilter !== "all") params.set("active", activeFilter);
    try {
      const nextUsers = await authenticatedRequest<AdminUser[]>(`/admin/users?${params.toString()}`);
      setUsers(nextUsers);
      setSelectedUserId((current) => {
        const userStillExists = current && nextUsers.some((user) => user.id === current);
        if (!userStillExists) setIsRoleDialogOpen(false);
        return userStillExists ? current : null;
      });
    } catch (caught) {
      setError(readError(caught));
    }
  }, [activeFilter, search]);

  useEffect(() => {
    const timeout = window.setTimeout(() => void loadUsers(), 250);
    return () => window.clearTimeout(timeout);
  }, [loadUsers]);

  useEffect(() => {
    setPage(1);
  }, [activeFilter, pageSize, search]);

  useEffect(() => {
    setPage((current) => Math.min(current, pageCount));
  }, [pageCount]);

  /** Creates or updates a user from the profile form. */
  async function submitUser(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    setBusy(true);
    clearFeedback();
    try {
      await authenticatedRequest(editingId ? `/admin/users/${editingId}` : "/admin/users", {
        method: editingId ? "PUT" : "POST",
        body: JSON.stringify(form),
      });
      setMessage(editingId ? "Usuario actualizado correctamente." : "Usuario creado. Su contraseña inicial es el documento.");
      cancelEdit();
      await Promise.all([loadUsers(), loadReferenceData()]);
    } catch (caught) {
      setError(readError(caught));
    } finally {
      setBusy(false);
    }
  }

  /** Opens one user in the editable profile form. */
  function editUser(user: AdminUser): void {
    setSelectedUserId(user.id);
    setEditingId(user.id);
    setForm({
      document_type: user.document_type,
      document_number: user.document_number,
      email: user.email,
      name: user.name,
      active: user.active,
    });
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  /** Opens focused role management for one user selected from the table. */
  function manageRoles(user: AdminUser): void {
    clearFeedback();
    setSelectedUserId(user.id);
    setRoleId("");
    setDepartmentId("");
    setDepartmentSearch("");
    setIsRoleDialogOpen(true);
  }

  /** Clears the user form and exits edit mode. */
  function cancelEdit(): void {
    setEditingId(null);
    setForm(EMPTY_FORM);
  }

  /** Toggles account activation while preserving the user history. */
  async function toggleUser(user: AdminUser): Promise<void> {
    if (user.id === selectedUserId && user.active) setSelectedUserId(null);
    await updateExistingUser(user, { active: !user.active }, user.active ? "Usuario desactivado." : "Usuario activado.");
  }

  /** Resets one password to the document number after explicit confirmation. */
  async function resetPassword(user: AdminUser): Promise<void> {
    if (!window.confirm(`La contraseña de ${user.name} volverá a ser su documento y deberá cambiarla. ¿Continuar?`)) return;
    await runAction(async () => {
      await authenticatedRequest(`/admin/users/${user.id}/reset-password`, { method: "POST" });
      setMessage("Contraseña reiniciada y sesiones anteriores cerradas.");
      await loadUsers();
    });
  }

  /** Assigns the selected role and institutional scope to one user. */
  async function assignRole(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    if (!selectedUser || !roleId || !departmentId || selectedAssignmentAlreadyExists) return;
    await runAction(async () => {
      await authenticatedRequest(`/admin/users/${selectedUser.id}/roles`, {
        method: "POST",
        body: JSON.stringify({ role_id: Number(roleId), department_id: Number(departmentId) }),
      });
      setRoleId("");
      setDepartmentId("");
      setDepartmentSearch("");
      setMessage("Rol asignado correctamente.");
      await loadUsers();
    });
  }

  /** Removes one scoped role assignment after confirmation. */
  async function removeRole(assignment: Assignment): Promise<void> {
    if (!selectedUser || !window.confirm(`¿Retirar el rol ${assignment.role_name} en ${assignment.department_name}?`)) return;
    await runAction(async () => {
      await authenticatedRequest(`/admin/users/${selectedUser.id}/roles/${assignment.assignment_id}`, { method: "DELETE" });
      setMessage("Asignación retirada.");
      await loadUsers();
    });
  }

  /** Updates one existing user while retaining untouched profile fields. */
  async function updateExistingUser(user: AdminUser, changes: Partial<typeof EMPTY_FORM>, success: string): Promise<void> {
    await runAction(async () => {
      await authenticatedRequest(`/admin/users/${user.id}`, {
        method: "PUT",
        body: JSON.stringify({
          document_type: user.document_type,
          document_number: user.document_number,
          email: user.email,
          name: user.name,
          active: user.active,
          ...changes,
        }),
      });
      setMessage(success);
      await Promise.all([loadUsers(), loadReferenceData()]);
    });
  }

  /** Runs a button action with shared progress and error feedback. */
  async function runAction(action: () => Promise<void>): Promise<void> {
    setBusy(true);
    clearFeedback();
    try { await action(); } catch (caught) { setError(readError(caught)); } finally { setBusy(false); }
  }

  function clearFeedback(): void {
    setMessage("");
    setError("");
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap gap-2">
        <button className={`tab-button ${activeSection === "users" ? "tab-button-active" : ""}`} type="button" onClick={() => setActiveSection("users")}>Usuarios y roles</button>
        <button className={`tab-button ${activeSection === "academic" ? "tab-button-active" : ""}`} type="button" onClick={() => setActiveSection("academic")}>Estructura académica</button>
      </div>

      {activeSection === "users" ? (
        <>
      <section className="grid gap-3 sm:grid-cols-2 xl:grid-cols-6">
        {[
          ["Usuarios activos", summary?.active_users ?? 0], ["Inactivos", summary?.inactive_users ?? 0],
          ["Roles", summary?.roles ?? 0], ["Unidades", summary?.departments ?? 0],
          ["Programas", summary?.programs ?? 0], ["Grupos", summary?.groups ?? 0],
        ].map(([label, value]) => (
          <div className="rounded-md border border-[var(--border-soft)] bg-[var(--surface)] p-4 shadow-sm" key={label}>
            <p className="text-xs font-semibold uppercase text-[var(--text-muted)]">{label}</p>
            <p className="mt-2 text-2xl font-semibold">{value}</p>
          </div>
        ))}
      </section>

      {message ? <p className="rounded-md border border-emerald-300 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{message}</p> : null}
      {error ? <p className="rounded-md border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-800">{error}</p> : null}

      <section className="grid gap-6 xl:grid-cols-[minmax(19rem,0.8fr)_minmax(0,1.7fr)]">
        <form className="space-y-4 rounded-md border border-[var(--border-soft)] bg-[var(--surface)] p-5 shadow-sm" onSubmit={submitUser}>
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-semibold">{editingId ? "Editar usuario" : "Crear usuario"}</h2>
            {editingId ? <button className="icon-button" type="button" title="Cancelar edición" onClick={cancelEdit}><X className="h-4 w-4" /></button> : null}
          </div>
          <label className="form-label">Nombre completo *<input className="form-input" required maxLength={150} placeholder="Ej. Usuario Demo" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></label>
          <label className="form-label">Correo institucional *<input className="form-input" required type="email" placeholder="usuario.demo@example.edu" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></label>
          <label className="form-label">Tipo de documento *<select className="form-input form-select" value={form.document_type} onChange={(e) => setForm({ ...form, document_type: e.target.value })}>{DOCUMENT_TYPES.map((type) => <option key={type}>{type}</option>)}</select></label>
          <label className="form-label">Número de documento *<input className="form-input" required maxLength={30} placeholder="Será la contraseña inicial" value={form.document_number} onChange={(e) => setForm({ ...form, document_number: e.target.value })} /></label>
          {editingId ? <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={form.active} onChange={(e) => setForm({ ...form, active: e.target.checked })} /> Usuario activo</label> : null}
          <button className="primary-button w-full" disabled={busy} type="submit">{editingId ? <Save className="h-4 w-4" /> : <Plus className="h-4 w-4" />}{editingId ? "Guardar cambios" : "Crear usuario"}</button>
        </form>

        <div className="space-y-4">
          <div className="grid gap-3 rounded-md border border-[var(--border-soft)] bg-[var(--surface)] p-4 shadow-sm sm:grid-cols-[minmax(18rem,1fr)_9rem_auto]">
            <input className="form-input" type="search" placeholder="Buscar por nombre, correo o cédula" value={search} onChange={(e) => setSearch(e.target.value)} />
            <select className="form-input form-select" aria-label="Filtrar por estado" value={activeFilter} onChange={(e) => setActiveFilter(e.target.value)}><option value="all">Todos</option><option value="true">Activos</option><option value="false">Inactivos</option></select>
            <button className="icon-button h-12 w-12" type="button" aria-label="Actualizar usuarios" title="Actualizar usuarios" onClick={() => void loadUsers()}><RefreshCw className="h-4 w-4" /></button>
          </div>
          <div className="overflow-x-auto rounded-md border border-[var(--border-soft)] bg-[var(--surface)] shadow-sm">
            <table className="min-w-full text-sm">
              <thead className="bg-[var(--brand-primary)] text-left text-white"><tr><th className="px-4 py-3">Usuario</th><th className="px-4 py-3">Documento</th><th className="px-4 py-3">Roles</th><th className="px-4 py-3">Estado</th><th className="px-4 py-3 text-right">Acciones</th></tr></thead>
              <tbody className="divide-y divide-[var(--border-soft)]">{paginatedUsers.map((user) => (
                <tr className={selectedUserId === user.id ? "bg-[var(--surface-muted)]" : ""} key={user.id}>
                  <td className="px-4 py-3"><button className="text-left font-semibold text-[var(--brand-info)]" type="button" onClick={() => manageRoles(user)}>{user.name}</button><p className="text-xs text-[var(--text-muted)]">{user.email}</p></td>
                  <td className="px-4 py-3">{user.document_number}</td>
                  <td className="px-4 py-3"><button className="inline-flex items-center gap-1.5 font-semibold text-[var(--brand-info)]" type="button" title="Gestionar roles" onClick={() => manageRoles(user)}><Shield className="h-4 w-4" />{user.roles?.length ?? 0}</button></td>
                  <td className="px-4 py-3"><span className={`inline-flex rounded-full px-2.5 py-1 text-xs font-semibold ${user.active ? "bg-emerald-100 text-emerald-800" : "bg-slate-200 text-slate-700"}`}>{user.active ? "Activo" : "Inactivo"}</span></td>
                  <td className="px-4 py-3"><div className="flex justify-end gap-1"><button className="icon-button" aria-label={`Gestionar roles de ${user.name}`} title="Gestionar roles" type="button" onClick={() => manageRoles(user)}><Shield className="h-4 w-4" /></button><button className="icon-button" aria-label={`Editar datos de ${user.name}`} title="Editar datos" type="button" onClick={() => editUser(user)}><Pencil className="h-4 w-4" /></button><button className="icon-button" title="Reiniciar contraseña" type="button" onClick={() => void resetPassword(user)}><KeyRound className="h-4 w-4" /></button><button className="icon-button" title={user.active ? "Desactivar" : "Activar"} type="button" onClick={() => void toggleUser(user)}>{user.active ? <UserX className="h-4 w-4" /> : <UserCheck className="h-4 w-4" />}</button></div></td>
                </tr>
              ))}</tbody>
            </table>
            {!users.length ? <p className="p-6 text-center text-sm text-[var(--text-muted)]">No se encontraron usuarios con estos filtros.</p> : null}
            {users.length ? (
              <div className="flex flex-col gap-3 border-t border-[var(--border-soft)] px-4 py-3 text-sm text-[var(--text-muted)] lg:flex-row lg:items-center lg:justify-between">
                <p>Mostrando {firstVisibleUser}-{lastVisibleUser} de {users.length} usuarios.</p>
                <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
                  <label className="flex items-center gap-2">
                    <span>Por página</span>
                    <select className="form-input form-select min-h-10 w-24 py-2" value={pageSize} onChange={(event) => setPageSize(Number(event.target.value))}>
                      {PAGE_SIZE_OPTIONS.map((option) => <option key={option} value={option}>{option}</option>)}
                    </select>
                  </label>
                  <div className="flex items-center gap-2">
                    <button className="icon-button h-10 w-10" disabled={currentPage === 1} type="button" aria-label="Página anterior" title="Página anterior" onClick={() => setPage((current) => Math.max(1, current - 1))}><ChevronLeft className="h-4 w-4" /></button>
                    <span className="min-w-24 text-center font-semibold text-[var(--text-primary)]">Página {currentPage} de {pageCount}</span>
                    <button className="icon-button h-10 w-10" disabled={currentPage === pageCount} type="button" aria-label="Página siguiente" title="Página siguiente" onClick={() => setPage((current) => Math.min(pageCount, current + 1))}><ChevronRight className="h-4 w-4" /></button>
                  </div>
                </div>
              </div>
            ) : null}
          </div>
        </div>
      </section>

      {selectedUser && isRoleDialogOpen ? (
        <div className="fixed inset-0 z-50 grid place-items-center p-4" role="dialog" aria-modal="true" aria-labelledby="role-dialog-title">
          <button className="absolute inset-0 bg-black/50" type="button" aria-label="Cerrar gestión de roles" onClick={() => setIsRoleDialogOpen(false)} />
          <section className="relative max-h-[90vh] w-full max-w-5xl overflow-y-auto rounded-md border border-[var(--border-soft)] bg-[var(--surface)] shadow-2xl">
            <header className="flex items-start justify-between gap-4 border-b border-[var(--border-soft)] px-5 py-4">
              <div className="flex min-w-0 items-start gap-3">
                <Shield className="mt-0.5 h-5 w-5 shrink-0 text-[var(--brand-info)]" />
                <div className="min-w-0"><h2 className="font-semibold" id="role-dialog-title">Roles de {selectedUser.name}</h2><p className="break-all text-sm text-[var(--text-muted)]">{selectedUser.email}</p></div>
              </div>
              <button className="icon-button shrink-0" type="button" aria-label="Cerrar gestión de roles" title="Cerrar" onClick={() => setIsRoleDialogOpen(false)}><X className="h-4 w-4" /></button>
            </header>

            <div className="space-y-5 p-5">
              <div><h3 className="font-semibold">Roles asignados</h3><p className="mt-1 text-sm text-[var(--text-muted)]">Cada rol se aplica solamente en la dependencia institucional indicada.</p></div>
              <div className="grid gap-2 xl:grid-cols-2">{selectedUser.roles?.map((assignment) => (
                <div className="flex items-start justify-between gap-3 rounded-md border border-[var(--border-soft)] px-4 py-3" key={assignment.assignment_id}><div className="min-w-0"><p className="font-semibold">{assignment.role_name}</p><p className="break-words text-sm text-[var(--text-muted)]" title={assignment.department_name}>{assignment.department_name}</p></div><button className="icon-button shrink-0" aria-label={`Retirar ${assignment.role_name}`} title="Retirar rol" type="button" onClick={() => void removeRole(assignment)}><X className="h-4 w-4" /></button></div>
              ))}</div>
              {!selectedUser.roles?.length ? <p className="rounded-md border border-dashed border-[var(--border-strong)] p-4 text-sm text-[var(--text-muted)]">Este usuario todavía no tiene roles asignados.</p> : null}

              <form className="space-y-4 border-t border-[var(--border-soft)] pt-5" onSubmit={assignRole}>
                <div><h3 className="font-semibold">Asignar otro rol</h3><p className="mt-1 text-sm text-[var(--text-muted)]">Selecciona el rol y la sede, división, facultad o dependencia que define su alcance.</p></div>
                <div className="grid gap-4 lg:grid-cols-[minmax(14rem,0.7fr)_minmax(26rem,1.3fr)]">
                  <label><span className="form-label">Rol <span className="required-mark">*</span></span><select className="form-input form-select" required value={roleId} onChange={(e) => setRoleId(e.target.value)}><option value="">Selecciona un rol</option>{roles.map((role) => <option key={role.id} value={role.id}>{role.name}</option>)}</select></label>
                  <div>
                    <span className="form-label">Alcance institucional <span className="required-mark">*</span></span>
                    <div className="rounded-md border border-[var(--border-soft)] bg-[var(--surface-muted)] p-3 shadow-sm">
                      <div className="flex items-center rounded-md border border-[var(--border-soft)] bg-[var(--surface-elevated)] px-3 focus-within:border-[var(--brand-info)] focus-within:shadow-[0_0_0_3px_color-mix(in_srgb,var(--brand-info)_18%,transparent)]">
                        <Search aria-hidden="true" className="mr-2 h-4 w-4 shrink-0 text-[var(--text-muted)]" />
                        <input
                          className="min-h-11 min-w-0 flex-1 bg-transparent text-sm text-[var(--text-primary)] outline-none placeholder:text-[var(--text-muted)]"
                          aria-label="Buscar alcance institucional"
                          placeholder="Buscar por sede, facultad, división, programa o código"
                          type="search"
                          value={departmentSearch}
                          onChange={(event) => setDepartmentSearch(event.target.value)}
                        />
                      </div>
                      {selectedDepartment ? (
                        <p className="mt-2 rounded-md bg-[var(--surface)] px-3 py-2 text-sm text-[var(--text-muted)]">
                          Seleccionado: <span className="font-semibold text-[var(--text-primary)]">{formatDepartmentLabel(selectedDepartment)}</span>
                        </p>
                      ) : null}
                      <div className="mt-3 max-h-72 overflow-y-auto rounded-md border border-[var(--border-soft)] bg-[var(--surface)]" role="listbox" aria-label="Dependencias institucionales">
                        {visibleDepartments.map((department) => {
                          const isSelected = departmentId === String(department.id);
                          return (
                            <button
                              className={`block w-full px-3 py-2 text-left text-sm transition hover:bg-[var(--surface-muted)] ${isSelected ? "bg-[var(--brand-primary)] text-white hover:bg-[var(--brand-primary)]" : ""}`}
                              key={department.id}
                              type="button"
                              role="option"
                              aria-selected={isSelected}
                              onClick={() => setDepartmentId(String(department.id))}
                            >
                              <span className="block font-semibold">{department.headquarter_name} · {department.name}</span>
                              <span className={`block text-xs ${isSelected ? "text-white/85" : "text-[var(--text-muted)]"}`}>
                                {[department.code, department.department_type].filter(Boolean).join(" · ") || "Dependencia institucional"}
                              </span>
                            </button>
                          );
                        })}
                        {!visibleDepartments.length ? <p className="px-3 py-4 text-sm text-[var(--text-muted)]">No encontré dependencias con ese texto.</p> : null}
                      </div>
                      {filteredDepartments.length > visibleDepartments.length ? (
                        <p className="mt-2 text-xs text-[var(--text-muted)]">Mostrando 80 de {filteredDepartments.length} resultados. Escribe más para afinar la búsqueda.</p>
                      ) : null}
                    </div>
                  </div>
                </div>
                {selectedAssignmentAlreadyExists ? <p className="rounded-md border border-amber-300 bg-amber-50 p-3 text-sm text-amber-800">El usuario ya tiene este rol en la dependencia seleccionada.</p> : null}
                <button className="primary-button px-5" disabled={busy || selectedAssignmentAlreadyExists || !roleId || !departmentId} type="submit">Asignar rol</button>
              </form>
            </div>
          </section>
        </div>
      ) : null}
        </>
      ) : (
        <AcademicAdministration />
      )}
    </div>
  );
}

/** Converts API and network failures into user-facing Spanish text. */
function readError(error: unknown): string {
  if (error instanceof ApiError) return error.message;
  return "No fue posible completar la operación. Revisa la conexión e inténtalo nuevamente.";
}

/** Builds the full visible label for one institutional department option. */
function formatDepartmentLabel(department: Department): string {
  return `${department.headquarter_name} · ${department.name}${department.department_type ? ` · ${department.department_type}` : ""}`;
}

/** Normalizes text before searching large institutional catalogs. */
function normalizeSearchTerm(value: string): string {
  return value.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim();
}
