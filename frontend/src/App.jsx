import { Link, NavLink, Route, Routes } from "react-router-dom";
import Oportunidades from "./pages/Oportunidades.jsx";
import Oportunidad from "./pages/Oportunidad.jsx";
import Documento from "./pages/Documento.jsx";
import Conocimiento from "./pages/Conocimiento.jsx";
import Login from "./pages/Login.jsx";
import Usuarios from "./pages/Usuarios.jsx";
import { Loading } from "./components/Feedback.jsx";
import Logo from "./components/Logo.jsx";
import ThemeToggle from "./components/ThemeToggle.jsx";
import { useAuth } from "./auth.jsx";

export default function App() {
  const { user, checking, logout } = useAuth();
  if (checking) return <main className="container"><Loading text="Comprobando la sesión…" /></main>;
  if (!user) return <Login />;
  return (
    <>
      <header className="topbar">
        <Link to="/" className="brand">
          <Logo />
          <span>Nordhaven · Ofertas</span>
        </Link>
        <nav aria-label="Principal">
          <NavLink to="/" end>
            Oportunidades
          </NavLink>
          <NavLink to="/conocimiento">Conocimiento corporativo</NavLink>
          {user.role === "admin" && <NavLink to="/usuarios">Usuarios</NavLink>}
        </nav>
        <div className="session">
          <ThemeToggle />
          <span>{user.name}</span>
          <button className="usa-button usa-button--unstyled" onClick={logout}>Salir</button>
        </div>
      </header>
      <main className="container">
        <Routes>
          <Route path="/" element={<Oportunidades />} />
          <Route path="/oportunidades/:id" element={<Oportunidad />} />
          <Route path="/documentos/:id" element={<Documento />} />
          <Route path="/conocimiento" element={<Conocimiento />} />
          {user.role === "admin" && <Route path="/usuarios" element={<Usuarios />} />}
          <Route path="*" element={<p>Página no encontrada. <Link to="/">Volver al inicio</Link></p>} />
        </Routes>
      </main>
    </>
  );
}
