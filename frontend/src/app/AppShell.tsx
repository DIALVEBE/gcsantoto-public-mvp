import {
  BarChart3,
  BookOpenCheck,
  ChevronDown,
  ClipboardCheck,
  ClipboardList,
  FileText,
  Globe2,
  GraduationCap,
  Eye,
  EyeOff,
  KeyRound,
  Loader2,
  Leaf,
  LogOut,
  Menu,
  Moon,
  Rocket,
  Search,
  ShieldCheck,
  Settings,
  Sun,
  X,
} from "lucide-react";
import { FormEvent, useMemo, useState } from "react";

import { changePassword } from "../lib/api-client";
import { buildNormalizedRoleSet, getNormalizedUserRoles, roleSetIntersects } from "../lib/roles";
import { readActiveRoleAssignmentId, writeActiveRoleAssignmentId } from "../lib/session-storage";
import type { ThemeMode } from "../lib/theme";
import type { AuthSession } from "../types/auth";
import { DashboardHome } from "../features/dashboard/DashboardHome";
import { EvidenceReviewPage } from "../features/evidence-review/EvidenceReviewPage";
import { AdminPage } from "../features/admin/AdminPage";
import type { DashboardModuleView } from "../features/dashboard/DashboardHome";
import { EnvironmentalPage } from "../features/environmental/EnvironmentalPage";
import { InnovationPage } from "../features/innovation/InnovationPage";
import { InternationalizationPage } from "../features/internationalization/InternationalizationPage";
import { PedagogicalPage } from "../features/pedagogical/PedagogicalPage";
import { SaberProPage } from "../features/saber-pro/SaberProPage";
import { SeaPage } from "../features/sea/SeaPage";
import { SyllabusPage } from "../features/syllabus/SyllabusPage";
import { TeacherSubmissionsPage } from "../features/teacher-submissions/TeacherSubmissionsPage";

type AppShellProps = {
  logoSrc: string;
  session: AuthSession;
  theme: ThemeMode;
  onSessionChange: (session: AuthSession) => void;
  onThemeChange: (theme: ThemeMode) => void;
  onLogout: () => void;
};

type AppView =
  | "dashboard"
  | "syllabus"
  | "environmental"
  | "pedagogical"
  | "internationalization"
  | "saber-pro"
  | "innovation"
  | "sea"
  | "evidence-review"
  | "teacher-submissions"
  | "admin";

type NavigationItem = {
  label: string;
  icon: typeof BarChart3;
  view?: AppView;
  allowedRoles?: Set<string>;
  keywords?: string[];
};

const ACADEMIC_ROLES = buildNormalizedRoleSet([
  "Admin",
  "Rector",
  "Vicerrector Académico",
  "Director DEA",
  "Decano División",
  "Decano Facultad",
  "Docente Currículo",
  "Docente",
]);

const SYLLABUS_ROLES = buildNormalizedRoleSet([
  "Admin",
  "Rector",
  "Vicerrector Académico",
  "Director DEA",
  "Decano División",
  "Decano Facultad",
  "Docente Currículo",
  "Docente",
  "Estudiante",
]);
const SEA_ROLES = buildNormalizedRoleSet([
  "Admin",
  "Rector",
  "Vicerrector Académico",
  "Director DEA",
  "Decano División",
  "Decano Facultad",
  "Docente Currículo",
  "Docente",
  "Docente SEA",
  "Estudiante",
]);
const ADMIN_ONLY_ROLES = buildNormalizedRoleSet(["Admin"]);
const CURRICULUM_LEADER_ROLES = buildNormalizedRoleSet(["Docente Currículo"]);
const TEACHER_ONLY_ROLES = buildNormalizedRoleSet(["Docente"]);
const navigationItems: NavigationItem[] = [
  { label: "Dashboard", icon: BarChart3, view: "dashboard", keywords: ["inicio", "principal", "pregrado", "posgrado", "programas"] },
  { label: "Mis entregas", icon: ClipboardCheck, view: "teacher-submissions", allowedRoles: TEACHER_ONLY_ROLES, keywords: ["mis evidencias", "estado", "aprobado", "cambios", "rechazado"] },
  { label: "Pre revisión", icon: ClipboardCheck, view: "evidence-review", allowedRoles: CURRICULUM_LEADER_ROLES, keywords: ["evidencias", "validar", "visto bueno", "pendientes"] },
  { label: "Administración", icon: Settings, view: "admin", allowedRoles: ADMIN_ONLY_ROLES, keywords: ["usuarios", "roles", "permisos", "estructura", "auditoria"] },
  { label: "Syllabus", icon: BookOpenCheck, view: "syllabus", allowedRoles: SYLLABUS_ROLES, keywords: ["encuestas", "bitacora", "reportes", "programas"] },
  { label: "Dimensión Ambiental", icon: Leaf, view: "environmental", allowedRoles: ACADEMIC_ROLES, keywords: ["ambiente", "ods", "sostenible", "reportes", "programas"] },
  { label: "Estrategias Pedagógicas", icon: ClipboardList, view: "pedagogical", allowedRoles: ACADEMIC_ROLES, keywords: ["didacticas", "estrategias", "catalogo", "proyectos", "reportes"] },
  { label: "Internacionalización", icon: Globe2, view: "internationalization", allowedRoles: ACADEMIC_ROLES, keywords: ["curriculo", "segunda lengua", "clases espejo", "reportes"] },
  { label: "Saber Pro", icon: GraduationCap, view: "saber-pro", allowedRoles: ACADEMIC_ROLES, keywords: ["pruebas", "competencias", "icfes", "reportes"] },
  { label: "Innovación", icon: Rocket, view: "innovation", allowedRoles: ACADEMIC_ROLES, keywords: ["emprendimiento", "iniciativas", "reportes"] },
  { label: "Ruta SEA", icon: FileText, view: "sea", allowedRoles: SEA_ROLES, keywords: ["seguimiento", "momentos", "mejoramiento", "prueba sea", "reportes"] },
];

/**
 * Renders the authenticated application frame with sidebar, topbar, and dashboard.
 *
 * @param props - Current session, theme, and shell actions.
 */
export function AppShell({ logoSrc, session, theme, onSessionChange, onThemeChange, onLogout }: AppShellProps) {
  const [activeView, setActiveView] = useState<AppView>("dashboard");
  const [isMobileNavigationOpen, setIsMobileNavigationOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [isSearchOpen, setIsSearchOpen] = useState(false);
  const [isProfileOpen, setIsProfileOpen] = useState(false);
  const [activeRoleAssignmentId, setActiveRoleAssignmentId] = useState<number | null>(() => {
    const storedAssignmentId = readActiveRoleAssignmentId();
    return session.user.roles.some((role) => role.assignment_id === storedAssignmentId)
      ? storedAssignmentId
      : session.user.roles[0]?.assignment_id ?? null;
  });
  const activeRole = session.user.roles.find((role) => role.assignment_id === activeRoleAssignmentId)
    ?? session.user.roles[0];
  const contextualSession = useMemo<AuthSession>(() => ({
    ...session,
    user: {
      ...session.user,
      roles: activeRole ? [activeRole] : [],
    },
  }), [activeRole, session]);
  const primaryRole = activeRole?.name ?? "Sin rol";
  const roleNames = getNormalizedUserRoles(contextualSession.user.roles);
  const visibleNavigationItems = navigationItems.filter((item) => canShowNavigationItem(item, roleNames));
  const visibleDashboardModules = visibleNavigationItems.filter(isDashboardModuleItem).map((item) => ({
    label: item.label,
    view: item.view,
    icon: item.icon,
  }));
  const searchResults = buildSearchResults(visibleNavigationItems, searchQuery);
  const currentDate = new Intl.DateTimeFormat("es-CO", {
    day: "2-digit",
    month: "long",
    year: "numeric",
  }).format(new Date());

  /**
   * Opens one app view and clears transient shell UI.
   *
   * @param view - App view selected by navigation, search, or dashboard cards.
   */
  function navigateToView(view: AppView): void {
    setActiveView(view);
    setIsMobileNavigationOpen(false);
    setIsSearchOpen(false);
    setSearchQuery("");
  }

  /** Changes the security context used by navigation and backend requests. */
  function handleRoleChange(assignmentId: number): void {
    writeActiveRoleAssignmentId(assignmentId);
    setActiveRoleAssignmentId(assignmentId);
    setActiveView("dashboard");
    setIsSearchOpen(false);
    setSearchQuery("");
  }

  /**
   * Opens the first matched search result when the user presses enter.
   *
   * @param event - Browser form submit event.
   */
  function handleSearchSubmit(event: FormEvent<HTMLFormElement>): void {
    event.preventDefault();
    const firstResult = searchResults.find((item): item is NavigationItem & { view: AppView } => Boolean(item.view));
    if (firstResult) {
      navigateToView(firstResult.view);
    }
  }

  return (
    <div className="min-h-screen bg-[var(--surface-muted)] text-[var(--text-primary)]">
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-72 border-r border-[var(--border-soft)] bg-[var(--surface)] lg:block">
        <div className="flex h-20 items-center border-b border-[var(--border-soft)] px-6">
          <img className="max-h-12 w-auto object-contain" src={logoSrc} alt="Universidad Santo Tomas Tunja" />
        </div>

        <NavigationList activeView={activeView} items={visibleNavigationItems} onNavigate={navigateToView} />
      </aside>

      {isMobileNavigationOpen ? (
        <div className="fixed inset-0 z-40 lg:hidden">
          <button
            className="absolute inset-0 bg-black/45"
            type="button"
            aria-label="Cerrar navegación"
            onClick={() => setIsMobileNavigationOpen(false)}
          />
          <aside className="relative h-full w-[min(20rem,86vw)] border-r border-[var(--border-soft)] bg-[var(--surface)] shadow-2xl">
            <div className="flex h-20 items-center justify-between border-b border-[var(--border-soft)] px-5">
              <img className="max-h-12 w-auto object-contain" src={logoSrc} alt="Universidad Santo Tomas Tunja" />
              <button className="icon-button" type="button" aria-label="Cerrar navegación" onClick={() => setIsMobileNavigationOpen(false)}>
                <X aria-hidden="true" className="h-5 w-5" />
              </button>
            </div>
            <NavigationList activeView={activeView} items={visibleNavigationItems} onNavigate={navigateToView} />
          </aside>
        </div>
      ) : null}

      <div className="lg:pl-72">
        <header className="sticky top-0 z-20 flex h-20 items-center gap-4 border-b border-[var(--border-soft)] bg-[var(--surface)] px-4 shadow-sm shadow-black/5 lg:px-8">
          <button className="icon-button lg:hidden" type="button" aria-label="Abrir navegación" onClick={() => setIsMobileNavigationOpen(true)}>
            <Menu aria-hidden="true" className="h-5 w-5" />
          </button>

          <form className="relative hidden max-w-md flex-1 md:block" onSubmit={handleSearchSubmit}>
            <div className="flex items-center rounded-md border border-[var(--border-soft)] bg-[var(--surface-muted)] px-3 py-2 focus-within:border-[var(--brand-info)] focus-within:shadow-[0_0_0_3px_color-mix(in_srgb,var(--brand-info)_18%,transparent)]">
              <Search aria-hidden="true" className="mr-2 h-4 w-4 shrink-0 text-[var(--text-muted)]" />
              <input
                className="min-w-0 flex-1 bg-transparent text-sm text-[var(--text-primary)] outline-none placeholder:text-[var(--text-muted)]"
                aria-label="Buscar módulos"
                placeholder="Buscar módulos, reportes o programas"
                type="search"
                value={searchQuery}
                onBlur={() => {
                  window.setTimeout(() => setIsSearchOpen(false), 120);
                }}
                onChange={(event) => {
                  setSearchQuery(event.target.value);
                  setIsSearchOpen(true);
                }}
                onFocus={() => setIsSearchOpen(true)}
              />
            </div>

            {isSearchOpen ? (
              <div className="absolute left-0 right-0 top-[calc(100%+0.5rem)] z-30 overflow-hidden rounded-md border border-[var(--border-soft)] bg-[var(--surface)] shadow-xl">
                <div className="border-b border-[var(--border-soft)] px-3 py-2 text-xs font-semibold uppercase text-[var(--text-muted)]">
                  {searchQuery.trim() ? "Resultados" : "Accesos rápidos"}
                </div>
                {searchResults.length ? (
                  <div className="max-h-80 overflow-y-auto p-2">
                    {searchResults.map((item) => (
                      <SearchResultButton
                        active={item.view === activeView}
                        item={item}
                        key={item.label}
                        onNavigate={navigateToView}
                      />
                    ))}
                  </div>
                ) : (
                  <p className="px-3 py-4 text-sm text-[var(--text-muted)]">No encontré módulos visibles con ese texto.</p>
                )}
              </div>
            ) : null}
          </form>

          <div className="ml-auto flex items-center gap-2">
            <button
              className="icon-button"
              type="button"
              aria-label={theme === "dark" ? "Activar modo claro" : "Activar modo oscuro"}
              onClick={() => onThemeChange(theme === "dark" ? "light" : "dark")}
            >
              {theme === "dark" ? <Sun aria-hidden="true" className="h-5 w-5" /> : <Moon aria-hidden="true" className="h-5 w-5" />}
            </button>

            <button
              className="flex min-w-0 max-w-[12rem] items-center gap-2 rounded-md border border-[var(--border-soft)] px-2 py-2 text-left transition hover:bg-[var(--surface-muted)] sm:max-w-[16rem] sm:gap-3 sm:px-3"
              type="button"
              aria-haspopup="dialog"
              aria-label="Abrir perfil"
              onClick={() => setIsProfileOpen(true)}
            >
              <div className="grid h-9 w-9 shrink-0 place-items-center rounded-md bg-[var(--brand-primary)] text-sm font-semibold text-white">
                {session.user.name.slice(0, 1).toUpperCase()}
              </div>
              <div className="min-w-0">
                <p className="truncate text-sm font-semibold">{session.user.name}</p>
                <p className="truncate text-xs text-[var(--text-muted)]">{primaryRole}</p>
              </div>
              <ChevronDown aria-hidden="true" className="h-4 w-4 text-[var(--text-muted)]" />
            </button>

            <button className="icon-button" type="button" aria-label="Cerrar sesión" onClick={onLogout}>
              <LogOut aria-hidden="true" className="h-5 w-5" />
            </button>
          </div>
        </header>

        <main className="mx-auto w-full max-w-[1600px] px-4 py-6 lg:px-8 2xl:px-10">
          <section className="mb-6 flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
            <div>
              <p className="text-sm font-medium text-[var(--text-muted)]">{currentDate}</p>
              <h1 className="mt-1 text-2xl font-semibold tracking-normal">
                {getViewTitle(activeView)}
              </h1>
            </div>
            <div className="inline-flex items-center gap-2 rounded-md border border-[var(--border-soft)] bg-[var(--surface)] px-3 py-2 text-sm text-[var(--text-muted)]">
              <ShieldCheck aria-hidden="true" className="h-4 w-4 text-[var(--brand-accent)]" />
              Alcance aplicado desde backend
            </div>
          </section>

          {activeView === "dashboard" ? (
            <DashboardHome
              session={contextualSession}
              modules={visibleDashboardModules}
              onNavigate={(view) => navigateToView(view)}
            />
          ) : activeView === "syllabus" ? (
            <SyllabusPage session={contextualSession} />
          ) : activeView === "environmental" ? (
            <EnvironmentalPage session={contextualSession} />
          ) : activeView === "internationalization" ? (
            <InternationalizationPage session={contextualSession} />
          ) : activeView === "saber-pro" ? (
            <SaberProPage session={contextualSession} />
          ) : activeView === "innovation" ? (
            <InnovationPage session={contextualSession} />
          ) : activeView === "sea" ? (
            <SeaPage session={contextualSession} />
          ) : activeView === "evidence-review" ? (
            <EvidenceReviewPage />
          ) : activeView === "teacher-submissions" ? (
            <TeacherSubmissionsPage />
          ) : activeView === "admin" ? (
            <AdminPage />
          ) : (
            <PedagogicalPage session={contextualSession} />
          )}
        </main>
      </div>

      {isProfileOpen ? (
        <ProfileDialog
          activeRoleAssignmentId={activeRoleAssignmentId}
          session={session}
          onClose={() => setIsProfileOpen(false)}
          onRoleChange={handleRoleChange}
          onSessionChange={onSessionChange}
        />
      ) : null}
    </div>
  );
}

/** Renders user details, active-role selection, and authenticated password change. */
function ProfileDialog({
  activeRoleAssignmentId,
  session,
  onClose,
  onRoleChange,
  onSessionChange,
}: {
  activeRoleAssignmentId: number | null;
  session: AuthSession;
  onClose: () => void;
  onRoleChange: (assignmentId: number) => void;
  onSessionChange: (session: AuthSession) => void;
}) {
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [showPasswords, setShowPasswords] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  async function handlePasswordChange(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    setError(null);
    setSuccess(null);
    if (newPassword !== confirmation) {
      setError("La confirmación no coincide con la nueva contraseña.");
      return;
    }
    setIsSubmitting(true);
    try {
      const nextSession = await changePassword(session.access_token, {
        current_password: currentPassword,
        new_password: newPassword,
      });
      onSessionChange(nextSession);
      setCurrentPassword("");
      setNewPassword("");
      setConfirmation("");
      setSuccess("La contraseña fue actualizada correctamente.");
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "No fue posible cambiar la contraseña.");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 grid place-items-center p-4" role="dialog" aria-modal="true" aria-labelledby="profile-title">
      <button className="absolute inset-0 bg-black/50" type="button" aria-label="Cerrar perfil" onClick={onClose} />
      <section className="relative max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-md border border-[var(--border-soft)] bg-[var(--surface)] shadow-2xl">
        <header className="flex items-center justify-between border-b border-[var(--border-soft)] px-5 py-4">
          <div>
            <h2 className="text-lg font-semibold" id="profile-title">Mi perfil</h2>
            <p className="text-sm text-[var(--text-muted)]">Datos personales y seguridad de la cuenta</p>
          </div>
          <button className="icon-button" type="button" aria-label="Cerrar perfil" onClick={onClose}>
            <X aria-hidden="true" className="h-5 w-5" />
          </button>
        </header>

        <div className="space-y-6 p-5">
          <div className="grid gap-4 rounded-md border border-[var(--border-soft)] bg-[var(--surface-muted)] p-4 sm:grid-cols-2">
            <ProfileValue label="Nombre" value={session.user.name} />
            <ProfileValue label="Correo institucional" value={session.user.email} />
            <ProfileValue label="Documento" value={session.user.document_number ?? "No registrado"} />
            <ProfileValue label="Roles asignados" value={String(session.user.roles.length)} />
          </div>

          <div>
            <label className="block" htmlFor="active-role">
              <span className="form-label">Rol activo</span>
              <select
                className="form-input form-select"
                id="active-role"
                value={activeRoleAssignmentId ?? ""}
                onChange={(event) => onRoleChange(Number(event.target.value))}
              >
                {session.user.roles.map((role) => (
                  <option key={role.assignment_id ?? `${role.id}-${role.department_id}`} value={role.assignment_id ?? ""}>
                    {role.name} - {role.department_name}
                  </option>
                ))}
              </select>
            </label>
            <p className="mt-2 text-sm text-[var(--text-muted)]">El menú, los permisos y el alcance de la información se ajustan al rol seleccionado.</p>
          </div>

          <form className="space-y-4 border-t border-[var(--border-soft)] pt-5" onSubmit={handlePasswordChange}>
            <div className="flex items-center gap-2">
              <KeyRound aria-hidden="true" className="h-5 w-5 text-[var(--brand-info)]" />
              <h3 className="font-semibold">Cambiar contraseña</h3>
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <ProfilePasswordField label="Contraseña actual" value={currentPassword} show={showPasswords} onChange={setCurrentPassword} />
              <div />
              <ProfilePasswordField label="Nueva contraseña" value={newPassword} show={showPasswords} onChange={setNewPassword} />
              <ProfilePasswordField label="Confirmar contraseña" value={confirmation} show={showPasswords} onChange={setConfirmation} />
            </div>
            <button className="flex items-center gap-2 text-sm font-medium text-[var(--brand-info)]" type="button" onClick={() => setShowPasswords((value) => !value)}>
              {showPasswords ? <EyeOff aria-hidden="true" className="h-4 w-4" /> : <Eye aria-hidden="true" className="h-4 w-4" />}
              {showPasswords ? "Ocultar contraseñas" : "Mostrar contraseñas"}
            </button>
            <p className="text-sm text-[var(--text-muted)]">Mínimo 10 caracteres y al menos tres tipos entre minúsculas, mayúsculas, números y símbolos.</p>
            {error ? <p className="rounded-md border border-red-300 bg-red-50 p-3 text-sm text-red-700">{error}</p> : null}
            {success ? <p className="rounded-md border border-emerald-300 bg-emerald-50 p-3 text-sm text-emerald-700">{success}</p> : null}
            <button className="primary-button w-full px-5 sm:w-fit" disabled={isSubmitting || !currentPassword || !newPassword || !confirmation} type="submit">
              {isSubmitting ? <Loader2 aria-hidden="true" className="h-4 w-4 animate-spin" /> : null}
              Actualizar contraseña
            </button>
          </form>
        </div>
      </section>
    </div>
  );
}

/** Displays one read-only user profile value. */
function ProfileValue({ label, value }: { label: string; value: string }) {
  return <div><p className="text-xs font-semibold uppercase text-[var(--text-muted)]">{label}</p><p className="mt-1 break-words text-sm font-medium">{value}</p></div>;
}

/** Displays a password input used by the profile security form. */
function ProfilePasswordField({ label, value, show, onChange }: { label: string; value: string; show: boolean; onChange: (value: string) => void }) {
  return <label className="block"><span className="form-label">{label} <span className="required-mark">*</span></span><input className="form-input" autoComplete={label === "Contraseña actual" ? "current-password" : "new-password"} required type={show ? "text" : "password"} value={value} onChange={(event) => onChange(event.target.value)} /></label>;
}

/**
 * Renders the sidebar navigation items in desktop and mobile layouts.
 *
 * @param props - Visible items, current view, and navigation action.
 */
function NavigationList({
  activeView,
  items,
  onNavigate,
}: {
  activeView: AppView;
  items: NavigationItem[];
  onNavigate: (view: AppView) => void;
}) {
  return (
    <nav className="max-h-[calc(100vh-5rem)] space-y-1 overflow-y-auto px-4 py-5">
      {items.map((item) => {
        const Icon = item.icon;
        return (
          <button
            className={`nav-item ${item.view === activeView ? "nav-item-active" : ""}`}
            key={item.label}
            disabled={!item.view}
            type="button"
            onClick={() => {
              if (item.view) {
                onNavigate(item.view);
              }
            }}
          >
            <Icon aria-hidden="true" className="h-4 w-4" />
            <span>{item.label}</span>
          </button>
        );
      })}
    </nav>
  );
}

/**
 * Renders one selectable search result in the topbar.
 *
 * @param props - Search result item, active state, and navigation action.
 */
function SearchResultButton({
  active,
  item,
  onNavigate,
}: {
  active: boolean;
  item: NavigationItem & { view: AppView };
  onNavigate: (view: AppView) => void;
}) {
  const Icon = item.icon;
  return (
    <button
      className={`flex w-full items-center gap-3 rounded-md px-3 py-2 text-left text-sm transition hover:bg-[var(--surface-muted)] ${
        active ? "bg-[var(--surface-muted)] text-[var(--brand-info)]" : "text-[var(--text-primary)]"
      }`}
      type="button"
      onClick={() => onNavigate(item.view)}
    >
      <Icon aria-hidden="true" className="h-4 w-4 shrink-0" />
      <span className="min-w-0">
        <span className="block font-semibold">{item.label}</span>
        <span className="block truncate text-xs text-[var(--text-muted)]">{getViewTitle(item.view)}</span>
      </span>
    </button>
  );
}

/**
 * Returns the topbar title for the selected application view.
 *
 * @param activeView - Current shell view.
 * @returns Human-readable title.
 */
function getViewTitle(activeView: AppView): string {
  if (activeView === "syllabus") {
    return "Seguimiento a Syllabus";
  }
  if (activeView === "environmental") {
    return "Dimensión Ambiental";
  }
  if (activeView === "pedagogical") {
    return "Estrategias Pedagógicas";
  }
  if (activeView === "internationalization") {
    return "Internacionalización del Currículo";
  }
  if (activeView === "saber-pro") {
    return "Pruebas Tipo Saber Pro";
  }
  if (activeView === "innovation") {
    return "Emprendimiento e Innovación";
  }
  if (activeView === "sea") {
    return "Ruta SEA";
  }
  if (activeView === "evidence-review") {
    return "Pre revisión de evidencias";
  }
  if (activeView === "teacher-submissions") {
    return "Mis entregas";
  }
  if (activeView === "admin") {
    return "Administración del sistema";
  }
  return "Dashboard institucional";
}

/**
 * Checks whether a navigation item should be visible for the current roles.
 *
 * @param item - Navigation item metadata.
 * @param roleNames - Role names assigned to the authenticated user.
 * @returns True when the item is visible.
 */
function canShowNavigationItem(item: NavigationItem, roleNames: Set<string>): boolean {
  if (!item.allowedRoles) {
    return true;
  }
  return roleSetIntersects(roleNames, item.allowedRoles);
}

/**
 * Checks whether a navigation item points to a dashboard module view.
 *
 * @param item - Navigation item metadata.
 * @returns True when the item can be opened from the dashboard cards.
 */
function isDashboardModuleItem(item: NavigationItem): item is NavigationItem & { view: DashboardModuleView } {
  return Boolean(item.view && item.view !== "dashboard" && item.view !== "admin" && item.view !== "evidence-review" && item.view !== "teacher-submissions");
}

/**
 * Builds the search result list from role-visible navigation items.
 *
 * @param items - Navigation items visible for the authenticated user.
 * @param query - Current search text.
 * @returns Matching navigable items, or quick links when the query is empty.
 */
function buildSearchResults(items: NavigationItem[], query: string): Array<NavigationItem & { view: AppView }> {
  const navigableItems = items.filter((item): item is NavigationItem & { view: AppView } => Boolean(item.view));
  const normalizedQuery = normalizeSearchText(query);
  if (!normalizedQuery) {
    return navigableItems.slice(0, 6);
  }
  return navigableItems.filter((item) => matchesNavigationSearch(item, normalizedQuery)).slice(0, 6);
}

/**
 * Checks whether one navigation item matches the normalized search query.
 *
 * @param item - Navigation item to evaluate.
 * @param normalizedQuery - Accent-insensitive lowercase search query.
 * @returns True when the item should appear in search results.
 */
function matchesNavigationSearch(item: NavigationItem & { view: AppView }, normalizedQuery: string): boolean {
  const searchableText = [
    item.label,
    getViewTitle(item.view),
    ...(item.keywords ?? []),
  ].join(" ");
  return normalizeSearchText(searchableText).includes(normalizedQuery);
}

/**
 * Normalizes search text so users can search without accents.
 *
 * @param value - Source text.
 * @returns Lowercase text without accent marks.
 */
function normalizeSearchText(value: string): string {
  return value
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .trim();
}
