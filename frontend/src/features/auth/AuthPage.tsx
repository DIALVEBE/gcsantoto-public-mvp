import {
  AlertCircle,
  ArrowLeft,
  CheckCircle2,
  Eye,
  EyeOff,
  KeyRound,
  Loader2,
  LockKeyhole,
  Mail,
  Moon,
  ShieldCheck,
  Sun,
} from "lucide-react";
import { FormEvent, useState } from "react";

import { changePassword, forgotPassword, login, resetPassword } from "../../lib/api-client";
import type { ThemeMode } from "../../lib/theme";
import type { AuthSession } from "../../types/auth";
import { TerminalDisplay } from "./TerminalDisplay";

type AuthPageProps = {
  logoSrc: string;
  session: AuthSession | null;
  theme: ThemeMode;
  onSessionChange: (session: AuthSession) => void;
  onThemeChange: (theme: ThemeMode) => void;
  onLogout: () => void;
};

type PublicAuthMode = "login" | "forgot-password" | "reset-password";

/**
 * Renders the public authentication screen and password-change flow.
 *
 * @param props - Current auth state, theme, and screen actions.
 */
export function AuthPage({
  logoSrc,
  session,
  theme,
  onSessionChange,
  onThemeChange,
  onLogout,
}: AuthPageProps) {
  const isPasswordChangeRequired = Boolean(session?.must_change_password);
  const [resetToken] = useState(() => readResetTokenFromUrl());
  const [publicMode, setPublicMode] = useState<PublicAuthMode>(() =>
    resetToken ? "reset-password" : "login",
  );
  const visibleMode = isPasswordChangeRequired ? "change-password" : publicMode;

  const headings = {
    "change-password": {
      title: "Actualiza tu contraseña",
      description: "Por seguridad, la contraseña inicial debe cambiarse antes de entrar a los módulos.",
    },
    login: {
      title: "Inicia sesión",
      description: "Usa tu correo institucional o documento para entrar a la plataforma gcSantoto.",
    },
    "forgot-password": {
      title: "Recupera tu acceso",
      description: "Escribe el correo registrado en gcSantoto y te enviaremos un enlace de recuperación.",
    },
    "reset-password": {
      title: "Crea una contraseña nueva",
      description: "El enlace es personal, solo puede usarse una vez y vence 30 minutos después de solicitarlo.",
    },
  } as const;

  return (
    <main className="grid min-h-screen bg-[var(--surface-muted)] text-[var(--text-primary)] lg:grid-cols-[minmax(480px,560px)_1fr]">
      <section className="flex min-h-screen flex-col border-r border-[var(--border-soft)] bg-[var(--surface)]">
        <div className="flex items-center justify-between px-6 py-5">
          <img className="h-14 w-auto max-w-[240px] object-contain" src={logoSrc} alt="Universidad Santo Tomas Tunja" />
          <button
            className="icon-button"
            type="button"
            aria-label={theme === "dark" ? "Activar modo claro" : "Activar modo oscuro"}
            onClick={() => onThemeChange(theme === "dark" ? "light" : "dark")}
          >
            {theme === "dark" ? <Sun aria-hidden="true" className="h-5 w-5" /> : <Moon aria-hidden="true" className="h-5 w-5" />}
          </button>
        </div>

        <div className="flex flex-1 items-center px-6 py-8">
          <div className="w-full">
            <div className="mb-8">
              <span className="inline-flex items-center gap-2 rounded-md border border-[var(--border-soft)] px-3 py-1.5 text-sm font-medium text-[var(--text-muted)]">
                <ShieldCheck aria-hidden="true" className="h-4 w-4 text-[var(--brand-accent)]" />
                Gestión curricular Santoto
              </span>
              <h1 className="mt-5 text-3xl font-semibold tracking-normal">
                {headings[visibleMode].title}
              </h1>
              <p className="mt-3 max-w-md text-sm leading-6 text-[var(--text-muted)]">
                {headings[visibleMode].description}
              </p>
            </div>

            {isPasswordChangeRequired && session ? (
              <ChangePasswordPanel session={session} onSessionChange={onSessionChange} onLogout={onLogout} />
            ) : publicMode === "forgot-password" ? (
              <ForgotPasswordPanel onBack={() => setPublicMode("login")} />
            ) : publicMode === "reset-password" ? (
              <ResetPasswordPanel
                token={resetToken}
                onBack={() => {
                  clearPasswordResetUrl();
                  setPublicMode("login");
                }}
              />
            ) : (
              <LoginPanel
                onForgotPassword={() => setPublicMode("forgot-password")}
                onSessionChange={onSessionChange}
              />
            )}
          </div>
        </div>
      </section>

      <AuthAside />
    </main>
  );
}

/**
 * Handles credential submission for the login form.
 *
 * @param props - Callback that receives the authenticated session.
 */
function LoginPanel({
  onForgotPassword,
  onSessionChange,
}: {
  onForgotPassword: () => void;
  onSessionChange: (session: AuthSession) => void;
}) {
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  /**
   * Sends credentials to the backend and stores the returned session.
   *
   * @param event - Browser form submit event.
   */
  async function handleSubmit(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    setError(null);
    setIsSubmitting(true);

    try {
      const nextSession = await login({ identifier, password });
      onSessionChange(nextSession);
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "No fue posible iniciar sesión.");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <form className="space-y-5" onSubmit={handleSubmit}>
      <FormField
        autoComplete="username"
        label="Correo o documento"
        name="identifier"
        placeholder="admin.demo@example.edu"
        value={identifier}
        onChange={setIdentifier}
      />
      <PasswordField
        autoComplete="current-password"
        label="Contraseña"
        name="password"
        showPassword={showPassword}
        value={password}
        onChange={setPassword}
        onToggleVisibility={() => setShowPassword((current) => !current)}
      />
      <div className="flex justify-end">
        <button
          className="text-sm font-semibold text-[var(--brand-primary)] hover:underline dark:text-[var(--brand-accent)]"
          type="button"
          onClick={onForgotPassword}
        >
          ¿Olvidaste tu contraseña?
        </button>
      </div>
      <ErrorMessage message={error} />
      <button className="primary-button w-full" disabled={isSubmitting} type="submit">
        {isSubmitting ? <Loader2 aria-hidden="true" className="h-5 w-5 animate-spin" /> : <LockKeyhole aria-hidden="true" className="h-5 w-5" />}
        Entrar
      </button>
    </form>
  );
}

/**
 * Requests a recovery email while preserving a generic account-safe response.
 *
 * @param props - Action used to return to the login form.
 */
function ForgotPasswordPanel({ onBack }: { onBack: () => void }) {
  const [email, setEmail] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  /**
   * Sends the recovery request to the backend.
   *
   * @param event - Browser form submit event.
   */
  async function handleSubmit(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    setError(null);
    setSuccess(null);
    setIsSubmitting(true);

    try {
      const response = await forgotPassword({ email });
      setSuccess(response.message);
    } catch (requestError) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : "No fue posible solicitar la recuperación de contraseña.",
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <form className="space-y-5" onSubmit={handleSubmit}>
      <FormField
        autoComplete="email"
        label="Correo institucional"
        name="recoveryEmail"
        placeholder="admin.demo@example.edu"
        type="email"
        value={email}
        onChange={setEmail}
      />
      <p className="text-sm leading-6 text-[var(--text-muted)]">
        Por seguridad, el sistema mostrará la misma confirmación aunque el correo no esté registrado.
      </p>
      <ErrorMessage message={error} />
      <SuccessMessage message={success} />
      <button className="primary-button w-full" disabled={isSubmitting || Boolean(success)} type="submit">
        {isSubmitting ? <Loader2 aria-hidden="true" className="h-5 w-5 animate-spin" /> : <Mail aria-hidden="true" className="h-5 w-5" />}
        Enviar enlace
      </button>
      <button className="secondary-button w-full" type="button" onClick={onBack}>
        <ArrowLeft aria-hidden="true" className="h-5 w-5" />
        Volver al login
      </button>
    </form>
  );
}

/**
 * Replaces a password by consuming the token included in the email link.
 *
 * @param props - Recovery token and action used to return to login.
 */
function ResetPasswordPanel({ token, onBack }: { token: string | null; onBack: () => void }) {
  const [newPassword, setNewPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  /**
   * Validates matching passwords and consumes the recovery token.
   *
   * @param event - Browser form submit event.
   */
  async function handleSubmit(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    setError(null);
    setSuccess(null);

    if (!token) {
      setError("El enlace de recuperación no contiene un token válido. Solicita uno nuevo.");
      return;
    }
    if (newPassword !== confirmation) {
      setError("Las contraseñas no coinciden.");
      return;
    }

    setIsSubmitting(true);
    try {
      const response = await resetPassword({ token, new_password: newPassword });
      clearPasswordResetUrl();
      setSuccess(response.message);
      setNewPassword("");
      setConfirmation("");
    } catch (requestError) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : "No fue posible restablecer la contraseña.",
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <form className="space-y-5" onSubmit={handleSubmit}>
      <PasswordField
        autoComplete="new-password"
        label="Nueva contraseña"
        name="resetPassword"
        showPassword={showPassword}
        value={newPassword}
        onChange={setNewPassword}
        onToggleVisibility={() => setShowPassword((current) => !current)}
      />
      <PasswordField
        autoComplete="new-password"
        label="Confirma la nueva contraseña"
        name="resetPasswordConfirmation"
        showPassword={showPassword}
        value={confirmation}
        onChange={setConfirmation}
        onToggleVisibility={() => setShowPassword((current) => !current)}
      />
      <div className="rounded-md border border-[var(--border-soft)] p-4 text-sm leading-6 text-[var(--text-muted)]">
        Mínimo 10 caracteres y al menos tres tipos entre minúsculas, mayúsculas, números y símbolos.
      </div>
      <ErrorMessage message={error} />
      <SuccessMessage message={success} />
      {!success ? (
        <button className="primary-button w-full" disabled={isSubmitting || !token} type="submit">
          {isSubmitting ? <Loader2 aria-hidden="true" className="h-5 w-5 animate-spin" /> : <KeyRound aria-hidden="true" className="h-5 w-5" />}
          Guardar nueva contraseña
        </button>
      ) : null}
      <button className="secondary-button w-full" type="button" onClick={onBack}>
        <ArrowLeft aria-hidden="true" className="h-5 w-5" />
        Volver al login
      </button>
    </form>
  );
}

/**
 * Handles mandatory password change after the first login.
 *
 * @param props - Current session and authentication actions.
 */
function ChangePasswordPanel({
  session,
  onSessionChange,
  onLogout,
}: {
  session: AuthSession;
  onSessionChange: (session: AuthSession) => void;
  onLogout: () => void;
}) {
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  /**
   * Sends the password-change request with the current access token.
   *
   * @param event - Browser form submit event.
   */
  async function handleSubmit(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    setError(null);
    setIsSubmitting(true);

    try {
      const nextSession = await changePassword(session.access_token, {
        current_password: currentPassword,
        new_password: newPassword,
      });
      onSessionChange(nextSession);
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "No fue posible cambiar la contraseña.");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <form className="space-y-5" onSubmit={handleSubmit}>
      <div className="rounded-md border border-[var(--border-soft)] bg-[var(--surface-muted)] p-4">
        <p className="text-sm font-semibold">{session.user.name}</p>
        <p className="mt-1 text-sm text-[var(--text-muted)]">{session.user.email}</p>
      </div>

      <PasswordField
        autoComplete="current-password"
        label="Contraseña actual"
        name="currentPassword"
        showPassword={showPassword}
        value={currentPassword}
        onChange={setCurrentPassword}
        onToggleVisibility={() => setShowPassword((current) => !current)}
      />
      <PasswordField
        autoComplete="new-password"
        label="Nueva contraseña"
        name="newPassword"
        showPassword={showPassword}
        value={newPassword}
        onChange={setNewPassword}
        onToggleVisibility={() => setShowPassword((current) => !current)}
      />

      <div className="rounded-md border border-[var(--border-soft)] p-4 text-sm text-[var(--text-muted)]">
        Mínimo 10 caracteres y al menos tres tipos entre minúsculas, mayúsculas, números y símbolos.
      </div>

      <ErrorMessage message={error} />
      <button className="primary-button w-full" disabled={isSubmitting} type="submit">
        {isSubmitting ? <Loader2 aria-hidden="true" className="h-5 w-5 animate-spin" /> : <ShieldCheck aria-hidden="true" className="h-5 w-5" />}
        Guardar contraseña
      </button>
      <button className="secondary-button w-full" type="button" onClick={onLogout}>
        Volver al login
      </button>
    </form>
  );
}

/**
 * Displays a standard text input field.
 *
 * @param props - Label, value, browser hints, and change callback.
 */
function FormField({
  autoComplete,
  label,
  name,
  placeholder,
  type = "text",
  value,
  onChange,
}: {
  autoComplete: string;
  label: string;
  name: string;
  placeholder: string;
  type?: "email" | "text";
  value: string;
  onChange: (value: string) => void;
}) {
  return (
    <label className="block">
      <span className="form-label">{label}</span>
      <input
        className="form-input"
        autoComplete={autoComplete}
        name={name}
        placeholder={placeholder}
        required
        type={type}
        value={value}
        onChange={(event) => onChange(event.target.value)}
      />
    </label>
  );
}

/**
 * Displays a password field with a visibility toggle.
 *
 * @param props - Label, value, browser hints, and field actions.
 */
function PasswordField({
  autoComplete,
  label,
  name,
  showPassword,
  value,
  onChange,
  onToggleVisibility,
}: {
  autoComplete: string;
  label: string;
  name: string;
  showPassword: boolean;
  value: string;
  onChange: (value: string) => void;
  onToggleVisibility: () => void;
}) {
  return (
    <label className="block">
      <span className="form-label">{label}</span>
      <span className="relative block">
        <input
          className="form-input pr-12"
          autoComplete={autoComplete}
          name={name}
          required
          type={showPassword ? "text" : "password"}
          value={value}
          onChange={(event) => onChange(event.target.value)}
        />
        <button className="password-toggle" type="button" onClick={onToggleVisibility}>
          {showPassword ? <EyeOff aria-hidden="true" className="h-5 w-5" /> : <Eye aria-hidden="true" className="h-5 w-5" />}
        </button>
      </span>
    </label>
  );
}

/**
 * Displays a backend or validation error message.
 *
 * @param props - Optional error message.
 */
function ErrorMessage({ message }: { message: string | null }) {
  if (!message) {
    return null;
  }

  return (
    <div className="flex items-start gap-2 rounded-md border border-red-300/70 bg-red-50 px-3 py-2 text-sm text-red-700 dark:border-red-900/60 dark:bg-red-950/40 dark:text-red-200">
      <AlertCircle aria-hidden="true" className="mt-0.5 h-4 w-4 flex-none" />
      <span>{message}</span>
    </div>
  );
}

/**
 * Displays a standard successful authentication message.
 *
 * @param props - Optional success message.
 */
function SuccessMessage({ message }: { message: string | null }) {
  if (!message) {
    return null;
  }

  return (
    <div className="flex items-start gap-2 rounded-md border border-emerald-300/70 bg-emerald-50 px-3 py-2 text-sm text-emerald-800 dark:border-emerald-900/60 dark:bg-emerald-950/40 dark:text-emerald-200">
      <CheckCircle2 aria-hidden="true" className="mt-0.5 h-4 w-4 flex-none" />
      <span>{message}</span>
    </div>
  );
}

/**
 * Reads the one-time recovery token from the current browser URL.
 *
 * @returns Recovery token when present.
 */
function readResetTokenFromUrl(): string | null {
  return new URLSearchParams(window.location.search).get("token");
}

/**
 * Removes the recovery token from browser history after use or cancellation.
 */
function clearPasswordResetUrl(): void {
  window.history.replaceState({}, document.title, "/");
}

/**
 * Renders institutional context next to the login panel.
 *
 */
function AuthAside() {
  return (
    <section className="relative hidden min-h-screen overflow-hidden bg-[#071425] lg:block">
      <TerminalDisplay />
      <div className="pointer-events-none absolute inset-0 bg-[linear-gradient(180deg,rgba(7,20,37,0.28),transparent_24%,transparent_74%,rgba(7,20,37,0.74))]" />

      <div className="relative flex h-full min-h-screen flex-col justify-between p-10 text-white">
        <div className="flex items-start justify-between font-mono text-[11px] uppercase text-white/55">
          <span>gcSantoto // acceso institucional</span>
          <img className="h-16 w-auto object-contain" src="/brand/santoto-30-horizontal-white.png" alt="Santo Tomas 30 años" />
        </div>

        <div className="flex items-end justify-between gap-6 font-mono text-[11px] uppercase text-white/55">
          <span>Universidad Santo Tomás Seccional Tunja</span>
          <span aria-hidden="true">Sistema en línea&nbsp; ●</span>
        </div>
      </div>
    </section>
  );
}
