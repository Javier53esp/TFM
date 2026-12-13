import { useState } from "react";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";
import { ErrorBanner, Loading } from "../components/Feedback.jsx";
import { useAction, useFetch } from "../hooks.js";
import Ayuda from "../components/Ayuda.jsx";

const ROLE = { admin: "Administrador", user: "Usuario" };

export default function Usuarios() {
  const { user: me } = useAuth();
  const users = useFetch(() => api.listUsers(), []);
  const action = useAction();
  const [form, setForm] = useState({ email: "", name: "", password: "", role: "user" });
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  async function create(e) {
    e.preventDefault();
    if (await action.run(() => api.createUser(form))) {
      setForm({ email: "", name: "", password: "", role: "user" });
      users.reload();
    }
  }

  async function change(id, data) {
    if (await action.run(() => api.updateUser(id, data))) users.reload();
  }

  async function resetPassword(u) {
    const password = window.prompt(`Nueva contraseña para ${u.email} (mínimo 10 caracteres):`);
    if (password) await change(u.id, { password });
  }

  return (
    <>
      <h1>Usuarios</h1>
      <form className="card form-row" onSubmit={create}>
        <label className="con-ayuda" aria-description="Nombre que se mostrará en la aplicación."><Ayuda texto="Nombre que se mostrará en la aplicación." />
          Nombre
          <input className="usa-input" value={form.name} onChange={set("name")} required />
        </label>
        <label className="con-ayuda" aria-description="Se usa para iniciar sesión. Debe ser único."><Ayuda texto="Se usa para iniciar sesión. Debe ser único." />
          Correo
          <input className="usa-input" type="email" value={form.email} onChange={set("email")} required />
        </label>
        <label className="con-ayuda" aria-description="Mínimo 10 caracteres. Entrégasela a la persona por un canal privado; puede cambiarse después."><Ayuda texto="Mínimo 10 caracteres. Entrégasela a la persona por un canal privado; puede cambiarse después." />
          Contraseña inicial
          <input className="usa-input" type="password" autoComplete="new-password" minLength={10} value={form.password} onChange={set("password")} required />
        </label>
        <label className="con-ayuda" aria-description="Usuario: trabaja con oportunidades, requisitos y contraste. Administrador: además gestiona usuarios y puede borrar conocimiento."><Ayuda texto="Usuario: trabaja con oportunidades, requisitos y contraste. Administrador: además gestiona usuarios y puede borrar conocimiento." />
          Rol
          <select className="usa-select" value={form.role} onChange={set("role")}>
            <option value="user">Usuario</option>
            <option value="admin">Administrador</option>
          </select>
        </label>
        <button className="usa-button" type="submit" disabled={action.busy}>Crear usuario</button>
      </form>
      <ErrorBanner error={action.error} />
      <ErrorBanner error={users.error} />
      {users.loading && <Loading />}
      <ul className="req-list">
        {(users.data ?? []).map((u) => (
          <li key={u.id} className="card">
            <div className="req-head">
              <strong>{u.name}</strong>
              <span className="muted">{u.email}</span>
              <span className="tag">{ROLE[u.role]}</span>
              {!u.active && <span className="tag tag-bad">Desactivado</span>}
              {u.id === me?.id && <span className="tag">Tú</span>}
            </div>
            <div className="actions">
              <button className="usa-button" disabled={action.busy} onClick={() => resetPassword(u)}>Cambiar contraseña</button>
              <button className="usa-button" disabled={action.busy} onClick={() => change(u.id, { role: u.role === "admin" ? "user" : "admin" })}>
                {u.role === "admin" ? "Pasar a usuario" : "Hacer administrador"}
              </button>
              <button className="usa-button" disabled={action.busy} onClick={() => change(u.id, { active: !u.active })}>
                {u.active ? "Desactivar" : "Activar"}
              </button>
            </div>
          </li>
        ))}
      </ul>
    </>
  );
}
