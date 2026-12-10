import { Link, NavLink, Route, Routes } from "react-router-dom";
import Oportunidades from "./pages/Oportunidades.jsx";
import Oportunidad from "./pages/Oportunidad.jsx";
import Documento from "./pages/Documento.jsx";
import Conocimiento from "./pages/Conocimiento.jsx";
import Instrucciones from "./pages/Instrucciones.jsx";
import Login from "./pages/Login.jsx";
import Usuarios from "./pages/Usuarios.jsx";
import { Loading } from "./components/Feedback.jsx";
import Icon from "./components/Icon.jsx";
import Logo from "./components/Logo.jsx";
import ThemeToggle from "./components/ThemeToggle.jsx";
import { useAuth } from "./auth.jsx";

export default function App() {
  const { user, checking, logout } = useAuth();
  if (checking) return <main className="container"><Loading text="Comprobando la sesión…" /></main>;
  if (!user) return <Login />;
  return (
    <>
      <div className="topbar-wrap">
        <header className="topbar">
          <Link to="/" className="brand">
            <Logo />
            <span>FICTICIA</span>
          </Link>
          <nav aria-label="Principal">
            <NavLink to="/" end>
              <Icon name="work" size={2} /> Oportunidades
            </NavLink>
            <NavLink to="/conocimiento">
              <Icon name="local_library" size={2} /> Conocimiento corporativo
            </NavLink>
            <NavLink to="/instrucciones">
              <Icon name="help" size={2} /> Instrucciones
            </NavLink>
            {user.role === "admin" && (
              <NavLink to="/usuarios">
                <Icon name="people" size={2} /> Usuarios
              </NavLink>
            )}
          </nav>
          <div className="session">
            <ThemeToggle />
            <span className="user-name" title={user.name}>
              <Icon name="person" size={2} /> {user.name}
            </span>
            <button className="usa-button usa-button--unstyled" onClick={logout}>
              <Icon name="logout" size={2} /> Salir
            </button>
          </div>
        </header>
      </div>
      <main className="container">
        <Routes>
          <Route path="/" element={<Oportunidades />} />
          <Route path="/oportunidades/:id" element={<Oportunidad />} />
          <Route path="/documentos/:id" element={<Documento />} />
          <Route path="/conocimiento" element={<Conocimiento />} />
          <Route path="/instrucciones" element={<Instrucciones />} />
          {user.role === "admin" && <Route path="/usuarios" element={<Usuarios />} />}
          <Route path="*" element={<p>Página no encontrada. <Link to="/">Volver al inicio</Link></p>} />
        </Routes>
      </main>
    </>
  );
}
