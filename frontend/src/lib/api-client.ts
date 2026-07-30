import { appConfig } from "./config";
import { readActiveRoleAssignmentId, readStoredSession, writeStoredSession } from "./session-storage";
import type {
  AuthMessageResponse,
  AuthSession,
  ChangePasswordRequest,
  ForgotPasswordRequest,
  LoginRequest,
  ResetPasswordRequest,
} from "../types/auth";

type RequestOptions = {
  token?: string;
  retryOnUnauthorized?: boolean;
};

const DOWNLOAD_TIMEOUT_MS = 10 * 60 * 1000;

/** Builds the optional header that restricts backend permissions to the selected role. */
function activeRoleHeaders(): Record<string, string> {
  const assignmentId = readActiveRoleAssignmentId();
  return assignmentId ? { "X-Active-Role-Assignment-Id": String(assignmentId) } : {};
}

export type DownloadedFile = {
  blob: Blob;
  filename?: string;
};

/**
 * Error raised when the API returns a non-successful HTTP response.
 */
export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

/**
 * Authenticates a user with email/document and password.
 *
 * @param payload - User credentials entered in the login form.
 * @returns The backend auth session.
 */
export async function login(payload: LoginRequest): Promise<AuthSession> {
  return apiRequest<AuthSession>(
    "/auth/login",
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
    { retryOnUnauthorized: false },
  );
}

/**
 * Changes the current user's password.
 *
 * @param token - Current access token.
 * @param payload - Current and new password values.
 * @returns A fresh backend auth session.
 */
export async function changePassword(token: string, payload: ChangePasswordRequest): Promise<AuthSession> {
  return apiRequest<AuthSession>(
    "/auth/change-password",
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
    { token },
  );
}

/**
 * Requests a one-time password recovery email.
 *
 * @param payload - Institutional email entered by the user.
 * @returns Generic response that never reveals whether the account exists.
 */
export async function forgotPassword(payload: ForgotPasswordRequest): Promise<AuthMessageResponse> {
  return apiRequest<AuthMessageResponse>(
    "/auth/forgot-password",
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
    { retryOnUnauthorized: false },
  );
}

/**
 * Consumes a one-time recovery token and stores a new password.
 *
 * @param payload - Recovery token and new password selected by the user.
 * @returns Backend confirmation message.
 */
export async function resetPassword(payload: ResetPasswordRequest): Promise<AuthMessageResponse> {
  return apiRequest<AuthMessageResponse>(
    "/auth/reset-password",
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
    { retryOnUnauthorized: false },
  );
}

/**
 * Rotates the persisted refresh token and returns a fresh session.
 *
 * @returns The refreshed auth session.
 */
export async function refreshSession(): Promise<AuthSession> {
  const session = readStoredSession();
  if (!session) {
    throw new ApiError("No active session was found.", 401);
  }

  const refreshedSession = await apiRequest<AuthSession>(
    "/auth/refresh",
    {
      method: "POST",
      body: JSON.stringify({ refresh_token: session.refresh_token }),
    },
    { retryOnUnauthorized: false },
  );
  writeStoredSession(refreshedSession);
  return refreshedSession;
}

/**
 * Sends an authenticated JSON request using the stored access token.
 *
 * @param path - API path relative to VITE_API_BASE_URL.
 * @param init - Fetch request options.
 * @returns Parsed JSON response.
 */
export async function authenticatedRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  const session = readStoredSession();
  if (!session) {
    throw new ApiError("No active session was found.", 401);
  }

  return apiRequest<T>(path, init, { token: session.access_token });
}

/**
 * Downloads an authenticated file and returns it as a browser Blob.
 *
 * @param path - API path relative to VITE_API_BASE_URL.
 * @returns File content and optional backend-provided filename.
 */
export async function authenticatedDownload(path: string): Promise<DownloadedFile> {
  const session = readStoredSession();
  if (!session) {
    throw new ApiError("No active session was found.", 401);
  }

  const response = await safeFetch(
    `${appConfig.apiBaseUrl}${path}`,
    {
      headers: {
        Authorization: `Bearer ${session.access_token}`,
        ...activeRoleHeaders(),
      },
    },
    DOWNLOAD_TIMEOUT_MS,
  );

  if (response.status === 401) {
    const refreshedSession = await refreshSession();
    const retryResponse = await safeFetch(
      `${appConfig.apiBaseUrl}${path}`,
      {
        headers: {
          Authorization: `Bearer ${refreshedSession.access_token}`,
          ...activeRoleHeaders(),
        },
      },
      DOWNLOAD_TIMEOUT_MS,
    );
    if (!retryResponse.ok) {
      throw new ApiError(await getErrorMessage(retryResponse), retryResponse.status);
    }
    return {
      blob: await retryResponse.blob(),
      filename: getDownloadFilename(retryResponse),
    };
  }

  if (!response.ok) {
    throw new ApiError(await getErrorMessage(response), response.status);
  }

  return {
    blob: await response.blob(),
    filename: getDownloadFilename(response),
  };
}

/**
 * Sends authenticated multipart form data using the stored access token.
 *
 * @param path - API path relative to VITE_API_BASE_URL.
 * @param formData - Multipart form data payload, usually including files.
 * @returns Parsed JSON response.
 */
export async function authenticatedFormDataRequest<T>(path: string, formData: FormData): Promise<T> {
  const session = readStoredSession();
  if (!session) {
    throw new ApiError("No active session was found.", 401);
  }

  const response = await safeFetch(`${appConfig.apiBaseUrl}${path}`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${session.access_token}`,
      ...activeRoleHeaders(),
    },
    body: formData,
  });

  if (response.status === 401) {
    const refreshedSession = await refreshSession();
    return authenticatedFormDataRequestWithToken<T>(path, formData, refreshedSession.access_token);
  }

  if (!response.ok) {
    throw new ApiError(await getErrorMessage(response), response.status);
  }

  return (await response.json()) as T;
}

/**
 * Sends a JSON request to the backend API and parses the response.
 *
 * @param path - API path relative to VITE_API_BASE_URL.
 * @param init - Fetch request options.
 * @param options - Auth and retry behavior.
 * @returns Parsed JSON response.
 */
async function apiRequest<T>(path: string, init: RequestInit, options: RequestOptions = {}): Promise<T> {
  const response = await safeFetch(`${appConfig.apiBaseUrl}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(options.token ? { Authorization: `Bearer ${options.token}` } : {}),
      ...(options.token ? activeRoleHeaders() : {}),
      ...init.headers,
    },
  });

  if (response.status === 401 && options.retryOnUnauthorized !== false) {
    const refreshedSession = await refreshSession();
    return apiRequest<T>(path, init, {
      ...options,
      token: refreshedSession.access_token,
      retryOnUnauthorized: false,
    });
  }

  if (!response.ok) {
    throw new ApiError(await getErrorMessage(response), response.status);
  }

  return (await response.json()) as T;
}

/**
 * Sends multipart form data with an explicit token after refresh.
 *
 * @param path - API path relative to VITE_API_BASE_URL.
 * @param formData - Multipart form data payload.
 * @param token - Access token to use.
 * @returns Parsed JSON response.
 */
async function authenticatedFormDataRequestWithToken<T>(path: string, formData: FormData, token: string): Promise<T> {
  const response = await safeFetch(`${appConfig.apiBaseUrl}${path}`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      ...activeRoleHeaders(),
    },
    body: formData,
  });

  if (!response.ok) {
    throw new ApiError(await getErrorMessage(response), response.status);
  }

  return (await response.json()) as T;
}

/**
 * Wraps browser network failures in a user-friendly API error.
 *
 * @param input - Request URL or request object.
 * @param init - Fetch options.
 * @returns Backend response.
 */
async function safeFetch(input: RequestInfo | URL, init?: RequestInit, timeoutMs?: number): Promise<Response> {
  const controller = timeoutMs ? new AbortController() : null;
  const timeoutId = controller
    ? window.setTimeout(() => {
        controller.abort();
      }, timeoutMs)
    : null;
  try {
    return await fetch(input, {
      ...init,
      signal: init?.signal ?? controller?.signal,
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") {
      throw new ApiError(
        "La descarga tardó demasiado. Intenta aplicar más filtros o descarga el informe sin adjuntos.",
        408,
      );
    }
    if (error instanceof TypeError) {
      throw new ApiError(
        "No fue posible conectar con el servidor. Verifica que el backend esté encendido e intenta de nuevo.",
        0,
      );
    }
    throw error;
  } finally {
    if (timeoutId !== null) {
      window.clearTimeout(timeoutId);
    }
  }
}

/**
 * Extracts a readable message from a backend error response.
 *
 * @param response - Failed fetch response.
 * @returns Human-readable error message.
 */
async function getErrorMessage(response: Response): Promise<string> {
  try {
    const payload = (await response.json()) as { detail?: unknown };
    return formatErrorDetail(payload.detail);
  } catch {
    return "The request could not be completed.";
  }
}

/**
 * Converts backend validation details into readable text.
 *
 * @param detail - Raw `detail` value returned by FastAPI.
 * @returns Human-readable error message.
 */
function formatErrorDetail(detail: unknown): string {
  if (typeof detail === "string") {
    return detail;
  }
  if (Array.isArray(detail)) {
    const messages = detail.map(formatValidationItem).filter(Boolean);
    return messages.length ? messages.join(" ") : "La solicitud no pudo completarse.";
  }
  if (detail && typeof detail === "object") {
    return JSON.stringify(detail);
  }
  return "La solicitud no pudo completarse.";
}

/**
 * Formats one FastAPI validation item.
 *
 * @param item - Validation item returned by FastAPI.
 * @returns Human-readable validation sentence.
 */
function formatValidationItem(item: unknown): string {
  if (!item || typeof item !== "object") {
    return "";
  }
  const data = item as { loc?: unknown[]; msg?: unknown };
  const location = Array.isArray(data.loc) ? data.loc.filter((part) => part !== "query" && part !== "body").join(".") : "";
  const message = typeof data.msg === "string" ? data.msg : "Valor inválido";
  return location ? `${location}: ${message}.` : `${message}.`;
}

/**
 * Reads a browser-safe filename from the content disposition header.
 *
 * @param response - Successful download response.
 * @returns Filename suggested by the backend, if present.
 */
function getDownloadFilename(response: Response): string | undefined {
  const disposition = response.headers.get("Content-Disposition");
  if (!disposition) {
    return undefined;
  }
  const utf8Match = disposition.match(/filename\*=UTF-8''([^;]+)/i);
  if (utf8Match?.[1]) {
    return decodeURIComponent(utf8Match[1]);
  }
  const asciiMatch = disposition.match(/filename="?([^";]+)"?/i);
  return asciiMatch?.[1];
}
