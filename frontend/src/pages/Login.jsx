import Logo from "../components/Logo.jsx";
import ThemeToggle from "../components/ThemeToggle.jsx";
import { useState } from "react";
import { useAuth } from "../auth.jsx";
import { ErrorBanner } from "../components/Feedback.jsx";
import { useAction } from "../hooks.js";

export default function Login() {
  const { login } = useAuth();
  const action = useAction();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  function submit(e) {
    e.preventDefault();
    action.run(() => login(email, password));
  }

  return (
    <main className="container login">
      <div className="login-toggle"><ThemeToggle /></div>
      <div className="login-brand">
        <Logo size={48} />
        <h1>Nordhaven · Ofertas comerciales</h1>
      </div>
      <form className="card form" onSubmit={submit}>
        <h2>Iniciar sesión</h2>
        <label>
          Correo
          <input className="usa-input" type="email" autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} required />
        </label>
        <label>
          Contraseña
          <input className="usa-input" type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} required />
        </label>
        <button className="usa-button" type="submit" disabled={action.busy}>
          {action.busy ? "Entrando…" : "Entrar"}
        </button>
        <ErrorBanner error={action.error} />
      </form>
    </main>
  );
}
