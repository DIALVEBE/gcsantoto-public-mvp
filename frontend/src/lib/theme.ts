export type ThemeMode = "light" | "dark";

const THEME_KEY = "gcsantoto.theme";

/**
 * Returns the initial theme from storage or the user's system preference.
 */
export function getInitialTheme(): ThemeMode {
  const savedTheme = window.localStorage.getItem(THEME_KEY);
  if (savedTheme === "light" || savedTheme === "dark") {
    return savedTheme;
  }

  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

/**
 * Applies the selected theme to the document root and persists it.
 *
 * @param theme - Theme mode selected by the user.
 */
export function applyTheme(theme: ThemeMode): void {
  document.documentElement.dataset.theme = theme;
  document.documentElement.classList.toggle("dark", theme === "dark");
  window.localStorage.setItem(THEME_KEY, theme);
}
