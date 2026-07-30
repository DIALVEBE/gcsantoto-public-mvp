import type { AuthSession } from "../types/auth";

const STORAGE_KEY = "gcsantoto.auth.session";
const ACTIVE_ROLE_KEY = "gcsantoto.auth.active-role-assignment";

/**
 * Reads the persisted auth session from browser storage.
 *
 * @returns The saved session or null when none exists.
 */
export function readStoredSession(): AuthSession | null {
  const rawSession = window.localStorage.getItem(STORAGE_KEY);
  if (!rawSession) {
    return null;
  }

  try {
    const session = JSON.parse(rawSession) as AuthSession;
    const usesLegacyRoleFormat = session.user.roles.some(
      (role) => typeof role.assignment_id !== "number",
    );
    if (usesLegacyRoleFormat) {
      clearStoredSession();
      return null;
    }
    return session;
  } catch {
    clearStoredSession();
    return null;
  }
}

/**
 * Persists an auth session in browser storage.
 *
 * @param session - Token session returned by the backend.
 */
export function writeStoredSession(session: AuthSession): void {
  window.localStorage.setItem(STORAGE_KEY, JSON.stringify(session));
  const selectedAssignmentId = readActiveRoleAssignmentId();
  const assignmentStillExists = session.user.roles.some(
    (role) => role.assignment_id === selectedAssignmentId,
  );
  if (!assignmentStillExists) {
    writeActiveRoleAssignmentId(session.user.roles[0]?.assignment_id ?? null);
  }
}

/** Returns the role assignment selected for the current browser session. */
export function readActiveRoleAssignmentId(): number | null {
  const rawValue = window.localStorage.getItem(ACTIVE_ROLE_KEY);
  if (!rawValue) {
    return null;
  }
  const parsedValue = Number(rawValue);
  return Number.isInteger(parsedValue) && parsedValue > 0 ? parsedValue : null;
}

/** Persists the role assignment that must govern navigation and API requests. */
export function writeActiveRoleAssignmentId(assignmentId: number | null): void {
  if (assignmentId === null) {
    window.localStorage.removeItem(ACTIVE_ROLE_KEY);
    return;
  }
  window.localStorage.setItem(ACTIVE_ROLE_KEY, String(assignmentId));
}

/**
 * Removes the persisted auth session.
 */
export function clearStoredSession(): void {
  window.localStorage.removeItem(STORAGE_KEY);
  window.localStorage.removeItem(ACTIVE_ROLE_KEY);
}
