import { screen } from "@testing-library/react";
import Instrucciones from "../pages/Instrucciones.jsx";
import { renderAt } from "./helpers.jsx";

describe("Instrucciones", () => {
  it("explica la idea general, el alcance y el paso a paso", async () => {
    renderAt("/instrucciones", <Instrucciones />, "/instrucciones");
    expect(await screen.findByRole("heading", { name: "La idea general" })).toBeInTheDocument();
    expect(screen.getAllByText("Viabilidad económica").length).toBeGreaterThan(0);
    expect(screen.queryByText("Próximamente")).not.toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Calcula la viabilidad económica" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Anota el resultado y consulta el histórico" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Paso a paso" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Inicia sesión" })).toBeInTheDocument();
  });
});
