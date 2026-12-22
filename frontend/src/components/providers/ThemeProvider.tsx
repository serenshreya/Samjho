"use client";

import React, { createContext, useContext, useEffect, useMemo, useState } from "react";
import { MotionConfig } from "motion/react";

import { themeToCssVars } from "@/themes/css";
import { DEFAULT_THEME_ID, getThemeById } from "@/themes/registry";
import type { ThemeTokens } from "@/themes/schema";

const THEME_STORAGE_KEY = "samjho.theme";
const CALM_STORAGE_KEY = "samjho.calmMode";

interface ThemeContextValue {
  theme: ThemeTokens;
  themeId: string;
  setThemeId: (id: string) => void;
  toggleLightMode: () => void;
  calmMode: boolean;
  setCalmMode: (value: boolean) => void;
  prefersReducedMotion: boolean;
  effectsEnabled: boolean;
}

const ThemeContext = createContext<ThemeContextValue | null>(null);

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const [themeId, setThemeIdState] = useState<string>(DEFAULT_THEME_ID);
  const [lastDarkThemeId, setLastDarkThemeId] = useState<string>(DEFAULT_THEME_ID);
  const [calmMode, setCalmModeState] = useState<boolean>(false);
  const [prefersReducedMotion, setPrefersReducedMotion] = useState<boolean>(false);

  useEffect(() => {
    try {
      const savedTheme = localStorage.getItem(THEME_STORAGE_KEY);
      if (savedTheme) {
        const resolved = getThemeById(savedTheme);
        setThemeIdState(resolved.id);
        if (resolved.mode === "dark") setLastDarkThemeId(resolved.id);
      }
      const savedCalm = localStorage.getItem(CALM_STORAGE_KEY);
      if (savedCalm === "true") setCalmModeState(true);
    } catch {
      // Storage unavailable (private mode); keep defaults safely.
    }

    const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
    setPrefersReducedMotion(mq.matches);
    const onChange = (event: MediaQueryListEvent) => setPrefersReducedMotion(event.matches);
    mq.addEventListener("change", onChange);
    return () => mq.removeEventListener("change", onChange);
  }, []);

  const theme = useMemo(() => getThemeById(themeId), [themeId]);
  const effectsEnabled = !calmMode && !prefersReducedMotion;

  useEffect(() => {
    const root = document.documentElement;
    const vars = themeToCssVars(theme);
    for (const [key, value] of Object.entries(vars)) {
      root.style.setProperty(key, value);
    }
    root.setAttribute("data-theme", theme.id);
    root.setAttribute("data-theme-mode", theme.mode);
    root.setAttribute("data-calm", effectsEnabled ? "false" : "true");
  }, [theme, effectsEnabled]);

  const setThemeId = (id: string) => {
    const resolved = getThemeById(id);
    setThemeIdState(resolved.id);
    if (resolved.mode === "dark") setLastDarkThemeId(resolved.id);
    try {
      localStorage.setItem(THEME_STORAGE_KEY, resolved.id);
    } catch {
      // Ignore storage errors
    }
  };

  const setCalmMode = (value: boolean) => {
    setCalmModeState(value);
    try {
      localStorage.setItem(CALM_STORAGE_KEY, String(value));
    } catch {
      // Ignore storage errors
    }
  };

  const toggleLightMode = () => {
    if (theme.mode === "dark") {
      setThemeId(theme.pack === "hogwarts-pack" ? "parchment" : "latte");
    } else {
      setThemeId(lastDarkThemeId);
    }
  };

  const value: ThemeContextValue = {
    theme,
    themeId: theme.id,
    setThemeId,
    toggleLightMode,
    calmMode,
    setCalmMode,
    prefersReducedMotion,
    effectsEnabled,
  };

  return (
    <ThemeContext.Provider value={value}>
      <MotionConfig reducedMotion={effectsEnabled ? "user" : "always"}>
        {children}
      </MotionConfig>
    </ThemeContext.Provider>
  );
}

export function useTheme(): ThemeContextValue {
  const ctx = useContext(ThemeContext);
  if (!ctx) {
    throw new Error("useTheme must be used inside ThemeProvider");
  }
  return ctx;
}
