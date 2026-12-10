import { screen } from "@testing-library/react";
import Instrucciones from "../pages/Instrucciones.jsx";
import { renderAt } from "./helpers.jsx";

describe("Instrucciones", () => {
  it("explica la idea general, el alcance y el paso a paso", async () => {
    renderAt("/instrucciones", <Instrucciones />, "/instrucciones");
    expect(await screen.findByRole("heading", { name: "La idea general" })).toBeInTheDocument();
    expect(screen.getByText("Viabilidad económica")).toBeInTheDocument();
    expect(screen.getAllByText("Próximamente").length).toBeGreaterThan(0);
    expect(screen.getByRole("heading", { name: "Paso a paso" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Inicia sesión" })).toBeInTheDocument();
  });
});
