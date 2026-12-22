import { describe, expect, it } from "vitest";

import { themeToCssVars } from "@/themes/css";
import { allThemes, coreThemes, DEFAULT_THEME_ID, getThemeById } from "@/themes/registry";

describe("theme token registry", () => {
  it("defaults to grand-hall when optional pack is enabled", () => {
    expect(DEFAULT_THEME_ID).toBe("grand-hall");
    expect(getThemeById("non-existent-theme").id).toBe("grand-hall");
  });

  it("ships all three required core themes", () => {
    const ids = coreThemes.map((t) => t.id);
    expect(ids).toContain("espresso-crema");
    expect(ids).toContain("latte");
    expect(ids).toContain("chat-style");
  });

  it("generates complete CSS variable maps with status colors for every theme", () => {
    for (const theme of allThemes) {
      const vars = themeToCssVars(theme);
      expect(vars["--bg-void"]).toBeTruthy();
      expect(vars["--text-main"]).toBeTruthy();
      expect(vars["--status-weak"]).toBeTruthy();
      expect(vars["--status-review"]).toBeTruthy();
      expect(vars["--status-mastered"]).toBeTruthy();
      expect(theme.swatches.length).toBeGreaterThanOrEqual(4);
    }
  });
});
