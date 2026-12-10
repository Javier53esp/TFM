import { Link, NavLink, Route, Routes } from "react-router-dom";
import Oportunidades from "./pages/Oportunidades.jsx";
import Oportunidad from "./pages/Oportunidad.jsx";
import Documento from "./pages/Documento.jsx";
import Conocimiento from "./pages/Conocimiento.jsx";

export default function App() {
  return (
    <>
      <header className="topbar">
        <Link to="/" className="brand">
          Ofertas comerciales
        </Link>
        <nav aria-label="Principal">
          <NavLink to="/" end>
            Oportunidades
          </NavLink>
          <NavLink to="/conocimiento">Conocimiento corporativo</NavLink>
        </nav>
      </header>
      <main className="container">
        <Routes>
          <Route path="/" element={<Oportunidades />} />
          <Route path="/oportunidades/:id" element={<Oportunidad />} />
          <Route path="/documentos/:id" element={<Documento />} />
          <Route path="/conocimiento" element={<Conocimiento />} />
          <Route path="*" element={<p>Página no encontrada. <Link to="/">Volver al inicio</Link></p>} />
        </Routes>
      </main>
    </>
  );
}
