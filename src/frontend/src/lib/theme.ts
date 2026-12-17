/** The reader's choice of colours; "" follows the system. It is a cookie so the server can apply it. */
export const THEME_COOKIE = "eidos_theme";

export type Theme = "" | "light" | "dark";

export const asTheme = (value: string | undefined): Theme =>
  value === "light" || value === "dark" ? value : "";
