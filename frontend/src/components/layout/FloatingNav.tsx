"use client";

import Link from "next/link";
import { useState } from "react";
import { BookOpen, Feather, Menu, Moon, Sparkles, Sun, X } from "lucide-react";

import { useTheme } from "@/components/providers/ThemeProvider";

const NAV_LINKS = [
  { href: "/#try-samjho", label: "Make notes" },
  { href: "/#how-it-works", label: "How it works" },
  { href: "/#themes-preview", label: "Themes" },
  { href: "/#cyber-preview", label: "Cyber Lab" },
];

export function FloatingNav() {
  const { theme, toggleLightMode, calmMode, setCalmMode } = useTheme();
  const [menuOpen, setMenuOpen] = useState(false);

  return (
    <header className="sticky top-0 z-50 w-full px-4 sm:px-8 lg:px-14 pt-4">
      <div className="max-w-[1380px] mx-auto rounded-full px-4 sm:px-6 py-2.5 flex items-center justify-between gap-3 border border-[var(--border-hair)] bg-[var(--bg-deep)]/85 backdrop-blur-xl shadow-lg">
        {/* Brand */}
        <Link href="/" className="flex items-center gap-2.5 group shrink-0">
          <span className="w-9 h-9 rounded-full border border-[var(--border-hair)] flex items-center justify-center bg-[var(--accent-dim)] text-[var(--accent-bright)] group-hover:scale-105 transition">
            <BookOpen className="w-4 h-4" aria-hidden="true" />
          </span>
          <span className="leading-none block">
            <span className="block font-display text-sm sm:text-base font-bold tracking-[0.14em] text-[var(--text-main)]">
              SAMJHO
            </span>
            <span className="block text-[10px] uppercase tracking-[0.2em] text-[var(--accent)] mt-0.5">
              {theme.subtitle}
            </span>
          </span>
        </Link>

        {/* Desktop Links */}
        <nav
          aria-label="Primary navigation"
          className="hidden lg:flex items-center gap-7 font-display text-[11px] uppercase tracking-[0.16em] text-[var(--text-muted)]"
        >
          {NAV_LINKS.map((link) => (
            <Link
              key={link.href}
              href={link.href}
              className="hover:text-[var(--accent-bright)] transition"
            >
              {link.label}
            </Link>
          ))}
        </nav>

        {/* Controls */}
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setCalmMode(!calmMode)}
            aria-pressed={calmMode}
            title={calmMode ? "Turn animations back on" : "Turn off animations for calm reading"}
            className="hidden sm:inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full border border-[var(--border-hair)] text-[11px] font-display uppercase tracking-[0.1em] text-[var(--text-main)] hover:border-[var(--accent-bright)] transition"
          >
            {calmMode ? (
              <Feather className="w-3.5 h-3.5 text-[var(--accent)]" aria-hidden="true" />
            ) : (
              <Sparkles className="w-3.5 h-3.5 text-[var(--accent)]" aria-hidden="true" />
            )}
            <span>{calmMode ? "Calm On" : "Calm"}</span>
          </button>

          <button
            type="button"
            onClick={toggleLightMode}
            aria-label={theme.mode === "dark" ? "Switch to light mode" : "Switch to dark mode"}
            className="inline-flex items-center justify-center w-9 h-9 rounded-full border border-[var(--border-hair)] text-[var(--text-main)] hover:border-[var(--accent-bright)] transition"
          >
            {theme.mode === "dark" ? (
              <Sun className="w-4 h-4" aria-hidden="true" />
            ) : (
              <Moon className="w-4 h-4" aria-hidden="true" />
            )}
          </button>

          <Link
            href="/#try-samjho"
            className="hidden sm:inline-flex items-center px-4 py-2 rounded-full text-[11px] font-display font-semibold uppercase tracking-[0.12em] bg-[var(--primary-cta)] text-[var(--primary-cta-text)] hover:brightness-110 transition shadow-md"
          >
            Make notes
          </Link>

          <button
            type="button"
            onClick={() => setMenuOpen((prev) => !prev)}
            aria-expanded={menuOpen}
            aria-controls="mobile-nav-drawer"
            aria-label={menuOpen ? "Close menu" : "Open menu"}
            className="lg:hidden inline-flex items-center justify-center w-9 h-9 rounded-full border border-[var(--border-hair)] text-[var(--text-main)]"
          >
            {menuOpen ? <X className="w-4 h-4" /> : <Menu className="w-4 h-4" />}
          </button>
        </div>
      </div>

      {/* Mobile Menu */}
      {menuOpen && (
        <nav
          id="mobile-nav-drawer"
          aria-label="Mobile navigation"
          className="lg:hidden mt-2 max-w-[1380px] mx-auto rounded-2xl border border-[var(--border-hair)] bg-[var(--bg-surface)]/95 backdrop-blur-xl p-4 shadow-xl flex flex-col gap-3"
        >
          {NAV_LINKS.map((link) => (
            <Link
              key={link.href}
              href={link.href}
              onClick={() => setMenuOpen(false)}
              className="font-display text-xs uppercase tracking-[0.16em] text-[var(--text-main)] py-1.5"
            >
              {link.label}
            </Link>
          ))}
          <button
            type="button"
            onClick={() => setCalmMode(!calmMode)}
            aria-pressed={calmMode}
            className="text-left font-display text-xs uppercase tracking-[0.16em] text-[var(--accent-bright)] py-1.5 border-t border-[var(--border-hair)] pt-3"
          >
            {calmMode ? "Calm mode: ON (click to enable effects)" : "Calm mode: OFF (click to reduce motion)"}
          </button>
        </nav>
      )}
    </header>
  );
}
