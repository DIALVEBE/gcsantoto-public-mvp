import { useEffect, useMemo, useState } from "react";

import { AppShell } from "./AppShell";
import { AuthPage } from "../features/auth/AuthPage";
import { applyTheme, getInitialTheme, type ThemeMode } from "../lib/theme";
import { clearStoredSession, readStoredSession, writeStoredSession } from "../lib/session-storage";
import type { AuthSession } from "../types/auth";

/**
 * Root component that coordinates theme, authentication state, and app layout.
 */
export function App() {
  const [theme, setTheme] = useState<ThemeMode>(() => getInitialTheme());
  const [session, setSession] = useState<AuthSession | null>(() => readStoredSession());

  useEffect(() => {
    applyTheme(theme);
  }, [theme]);

  const logoSrc = useMemo(
    () =>
      theme === "dark"
        ? "/brand/santoto-horizontal-white.png"
        : "/brand/santoto-horizontal-blue.png",
    [theme],
  );

  /**
   * Persists the authenticated session returned by login or password change.
   *
   * @param nextSession - New backend auth session.
   */
  function handleSessionChange(nextSession: AuthSession): void {
    writeStoredSession(nextSession);
    setSession(nextSession);
  }

  /**
   * Clears the current session and returns to the login screen.
   */
  function handleLogout(): void {
    clearStoredSession();
    setSession(null);
  }

  if (!session || session.must_change_password) {
    return (
      <AuthPage
        logoSrc={logoSrc}
        session={session}
        theme={theme}
        onSessionChange={handleSessionChange}
        onThemeChange={setTheme}
        onLogout={handleLogout}
      />
    );
  }

  return (
    <AppShell
      logoSrc={logoSrc}
      session={session}
      theme={theme}
      onSessionChange={handleSessionChange}
      onThemeChange={setTheme}
      onLogout={handleLogout}
    />
  );
}
