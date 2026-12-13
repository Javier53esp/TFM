import Logo from "../components/Logo.jsx";
import ThemeToggle from "../components/ThemeToggle.jsx";
import { useState } from "react";
import { useAuth } from "../auth.jsx";
import { ErrorBanner } from "../components/Feedback.jsx";
import { useAction } from "../hooks.js";
import Ayuda from "../components/Ayuda.jsx";

const FEATURES = [
  ["Extrae los requisitos del pliego", "Cada requisito con su cita textual, verificada por código."],
  ["Contrasta con el conocimiento de la empresa", "Compara requisito a requisito con lo que ya sabéis hacer y detecta brechas."],
  ["Calcula la viabilidad económica", "Importes y porcentajes calculados por código, no inventados."],
  ["Propone mejoras de la oferta", "Borradores editables; lo que modificas queda marcado."],
];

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
    <main className="login-split">
      <section className="login-hero" aria-label="Qué es esta aplicación">
        <div className="login-brand">
          <Logo size={40} />
          <h1>FICTICIA · Ofertas comerciales</h1>
        </div>
        <h2>Prepara ofertas y licitaciones con menos esfuerzo y más control</h2>
        <p className="login-lead">Sube un pliego, deja que la IA te proponga un borrador y revisa cada punto. Tú decides siempre.</p>
        <ul className="login-features">
          {FEATURES.map(([title, text]) => (
            <li key={title}>
              <b>{title}</b>
              <span>{text}</span>
            </li>
          ))}
        </ul>
        <p className="login-principle">La IA propone y tú decides: todo resultado es un borrador revisable y editable.</p>
      </section>
      <section className="login-access">
        <div className="login-toggle"><ThemeToggle /></div>
        <form className="card form" onSubmit={submit}>
          <h2>Iniciar sesión</h2>
          <label className="con-ayuda" aria-description="El correo con el que se creó tu cuenta."><Ayuda texto="El correo con el que se creó tu cuenta." />
            Correo
            <input className="usa-input" type="email" autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </label>
          <label className="con-ayuda" aria-description="No hay registro propio: si no la recuerdas, pide a un administrador que te cree o cambie la contraseña."><Ayuda texto="No hay registro propio: si no la recuerdas, pide a un administrador que te cree o cambie la contraseña." />
            Contraseña
            <input className="usa-input" type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} required />
          </label>
          <button className="usa-button" type="submit" disabled={action.busy}>
            {action.busy ? "Entrando…" : "Entrar"}
          </button>
          <ErrorBanner error={action.error} />
        </form>
        <p className="login-note">¿Sin cuenta? Pídela a un administrador.</p>
      </section>
    </main>
  );
}
