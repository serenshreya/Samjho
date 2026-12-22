import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
}));

import { HomeClient } from "@/components/home/HomeClient";
import { ThemeProvider } from "@/components/providers/ThemeProvider";

describe("Home screen", () => {
  it("renders the headline, 4 floating card titles, and 3-step Hinglish default form", () => {
    render(
      <ThemeProvider>
        <HomeClient />
      </ThemeProvider>,
    );

    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(/Lecture in/i);
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(/Samajh out/i);
    expect(screen.getByRole("heading", { name: "Research Paper" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Revision Sheet" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Flowchart" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Flashcards" })).toBeInTheDocument();

    const langSelect = screen.getByLabelText(/Language/i) as HTMLSelectElement;
    expect(langSelect.value).toBe("hinglish");
  });

  it("toggles Calm mode cleanly", () => {
    render(
      <ThemeProvider>
        <HomeClient />
      </ThemeProvider>,
    );

    const calmBtn = screen.getByRole("button", { name: /^Calm$/i });
    fireEvent.click(calmBtn);
    expect(document.documentElement.getAttribute("data-calm")).toBe("true");
  });

  it("shows a helpful error instead of clearing input when an invalid link is submitted", () => {
    render(
      <ThemeProvider>
        <HomeClient />
      </ThemeProvider>,
    );

    const input = screen.getByLabelText(/Paste a lecture link or topic/i) as HTMLInputElement;
    fireEvent.change(input, { target: { value: "http://127.0.0.1:9000/private" } });
    fireEvent.submit(input.closest("form")!);

    expect(screen.getByRole("alert")).toHaveTextContent(/Private or local network links are blocked/i);
    expect(input.value).toBe("http://127.0.0.1:9000/private");
  });

  it("switches preview tabs and flips flashcards accessibly", () => {
    render(
      <ThemeProvider>
        <HomeClient />
      </ThemeProvider>,
    );

    const flashcardTab = screen.getByRole("tab", { name: "Flashcards" });
    fireEvent.click(flashcardTab);
    expect(flashcardTab).toHaveAttribute("aria-selected", "true");

    const heroCard = screen.getByRole("button", {
      name: /Why does active recall beat re-reading/i,
    });
    expect(heroCard).toHaveAttribute("aria-pressed", "false");
    fireEvent.click(heroCard);
    expect(heroCard).toHaveAttribute("aria-pressed", "true");
  });
});
