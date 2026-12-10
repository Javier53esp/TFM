import { useEffect, useState } from "react";
import { applyTheme, initialTheme } from "../theme.js";

export default function ThemeToggle() {
  const [theme, setTheme] = useState(initialTheme);
  useEffect(() => applyTheme(theme), [theme]);
  const dark = theme === "dark";
  return (
    <button type="button" className="theme-toggle" aria-pressed={dark} onClick={() => setTheme(dark ? "light" : "dark")}>
      <span aria-hidden="true">{dark ? "☀" : "☾"}</span> {dark ? "Modo claro" : "Modo oscuro"}
    </button>
  );
}
