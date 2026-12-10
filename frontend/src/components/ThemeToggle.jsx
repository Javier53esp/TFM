import { useEffect, useState } from "react";
import { MoonIcon, SunIcon } from "./Icon.jsx";
import { applyTheme, initialTheme } from "../theme.js";

export default function ThemeToggle() {
  const [theme, setTheme] = useState(initialTheme);
  useEffect(() => applyTheme(theme), [theme]);
  const dark = theme === "dark";
  return (
    <button type="button" className="theme-toggle" aria-pressed={dark} onClick={() => setTheme(dark ? "light" : "dark")}>
      {dark ? <SunIcon /> : <MoonIcon />}
      <span className="theme-toggle-label">{dark ? "Modo claro" : "Modo oscuro"}</span>
    </button>
  );
}
