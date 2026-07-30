import type { AuthRole } from "../types/auth";

/**
 * Builds a normalized role-name set for permission checks.
 *
 * @param roleNames - Human-readable role names.
 * @returns Normalized role set.
 */
export function buildNormalizedRoleSet(roleNames: string[]): Set<string> {
  return new Set(roleNames.map(normalizeRoleName));
}

/**
 * Builds a normalized role-name set from authenticated user roles.
 *
 * @param roles - Roles returned by the backend auth session.
 * @returns Normalized role set.
 */
export function getNormalizedUserRoles(roles: AuthRole[]): Set<string> {
  return buildNormalizedRoleSet(roles.map((role) => role.name));
}

/**
 * Checks whether the user has at least one accepted role.
 *
 * @param userRoles - Normalized roles assigned to the current user.
 * @param acceptedRoles - Normalized roles accepted for an action.
 * @returns True when any role matches.
 */
export function roleSetIntersects(userRoles: Set<string>, acceptedRoles: Set<string>): boolean {
  for (const roleName of userRoles) {
    if (acceptedRoles.has(roleName)) {
      return true;
    }
  }
  return false;
}

/**
 * Normalizes role names so frontend permission checks tolerate casing,
 * accidental extra spaces, and accent differences.
 *
 * @param roleName - Raw role name.
 * @returns Normalized role name.
 */
function normalizeRoleName(roleName: string): string {
  return roleName
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .trim()
    .replace(/\s+/g, " ")
    .toLowerCase();
}
