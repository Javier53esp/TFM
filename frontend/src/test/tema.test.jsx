import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import Accordion from "../components/Accordion.jsx";
import ThemeToggle from "../components/ThemeToggle.jsx";

describe("Accordion (USWDS)", () => {
  it("se abre y cierra con el teclado y expone aria-expanded", async () => {
    const user = userEvent.setup();
    render(<Accordion title="Evidencias (2)"><p>Contenido</p></Accordion>);
    const btn = screen.getByRole("button", { name: "Evidencias (2)" });
    expect(btn).toHaveAttribute("aria-expanded", "false");
    expect(screen.queryByText("Contenido")).not.toBeVisible();
    btn.focus();
    await user.keyboard("{Enter}");
    expect(btn).toHaveAttribute("aria-expanded", "true");
    expect(screen.getByText("Contenido")).toBeVisible();
    await user.keyboard(" ");
    expect(btn).toHaveAttribute("aria-expanded", "false");
  });
});

describe("Cambio de tema", () => {
  it("alterna entre claro y oscuro y lo recuerda", async () => {
    localStorage.clear();
    const user = userEvent.setup();
    render(<ThemeToggle />);
    await user.click(screen.getByRole("button", { name: /modo oscuro/i }));
    expect(document.documentElement.dataset.theme).toBe("dark");
    expect(localStorage.getItem("tfm:theme")).toBe("dark");
    await user.click(screen.getByRole("button", { name: /modo claro/i }));
    expect(document.documentElement.dataset.theme).toBe("light");
  });
});
