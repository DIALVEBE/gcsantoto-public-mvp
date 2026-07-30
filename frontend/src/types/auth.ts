/**
 * Role assignment returned by the backend for the authenticated user.
 */
export type AuthRole = {
  id: number;
  assignment_id: number | null;
  name: string;
  department_id: number | null;
  department_name: string | null;
  department_parent_id: number | null;
  department_type_id: number | null;
  headquarter_id: number | null;
};

/**
 * Current user profile returned by authentication endpoints.
 */
export type AuthUser = {
  id: number;
  email: string;
  name: string;
  document_number: string | null;
  must_change_password: boolean;
  roles: AuthRole[];
};

/**
 * Token session returned after login, refresh, or password change.
 */
export type AuthSession = {
  access_token: string;
  refresh_token: string;
  token_type: "bearer";
  expires_in: number;
  refresh_expires_in: number;
  must_change_password: boolean;
  user: AuthUser;
};

/**
 * Login payload accepted by the backend.
 */
export type LoginRequest = {
  identifier: string;
  password: string;
};

/**
 * Password-change payload accepted by the backend.
 */
export type ChangePasswordRequest = {
  current_password: string;
  new_password: string;
};

/**
 * Password recovery email payload accepted by the backend.
 */
export type ForgotPasswordRequest = {
  email: string;
};

/**
 * One-time password reset payload accepted by the backend.
 */
export type ResetPasswordRequest = {
  token: string;
  new_password: string;
};

/**
 * Generic public authentication response returned by the backend.
 */
export type AuthMessageResponse = {
  message: string;
};
