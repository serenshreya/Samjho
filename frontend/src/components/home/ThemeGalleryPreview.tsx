"use client";

import { useEffect, useRef, useState } from "react";
import { Palette, Sparkles, X } from "lucide-react";

import { useTheme } from "@/components/providers/ThemeProvider";
import { coreThemes, getSortingQuiz, optionalPacks } from "@/themes/registry";
import type { ThemeTokens } from "@/themes/schema";

export function ThemeGalleryPreview() {
  const { themeId, setThemeId } = useTheme();
  const [quizOpen, setQuizOpen] = useState(false);
  const [quizIndex, setQuizIndex] = useState(0);
  const [scores, setScores] = useState<Record<string, number>>({});
  const [winnerId, setWinnerId] = useState<string | null>(null);
  const closeBtnRef = useRef<HTMLButtonElement | null>(null);

  const sortingQuiz = getSortingQuiz();

  useEffect(() => {
    if (!quizOpen) return;
    closeBtnRef.current?.focus();
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") setQuizOpen(false);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [quizOpen]);

  const startQuiz = () => {
    setQuizIndex(0);
    setScores({});
    setWinnerId(null);
    setQuizOpen(true);
  };

  const answerQuiz = (chosenThemeId: string) => {
    if (!sortingQuiz) return;
    const nextScores = { ...scores, [chosenThemeId]: (scores[chosenThemeId] ?? 0) + 1 };
    setScores(nextScores);
    if (quizIndex + 1 >= sortingQuiz.length) {
      const winner = Object.entries(nextScores).sort((a, b) => b[1] - a[1])[0]?.[0];
      if (winner) {
        setWinnerId(winner);
        setThemeId(winner);
      }
    } else {
      setQuizIndex((prev) => prev + 1);
    }
  };

  const renderCard = (item: ThemeTokens) => {
    const active = item.id === themeId;
    return (
      <div
        key={item.id}
        className={`rounded-2xl p-5 border flex flex-col justify-between min-h-[210px] transition ${
          active
            ? "border-[var(--accent-bright)] ring-1 ring-[var(--accent)] bg-[var(--bg-surface)]"
            : "border-[var(--border-hair)] bg-[var(--bg-surface)]/80 hover:border-[var(--accent)]"
        }`}
      >
        <div>
          <div className="flex items-center justify-between gap-2 mb-3">
            <span className="font-display text-[10px] uppercase tracking-[0.18em] text-[var(--accent)]">
              {item.mode === "light" ? "Light mode" : "Dark mode"}
            </span>
            <span className="flex items-center gap-1" aria-hidden="true">
              {item.swatches.slice(0, 4).map((hex) => (
                <span
                  key={hex}
                  className="w-3.5 h-3.5 rounded-full border border-white/25"
                  style={{ backgroundColor: hex }}
                />
              ))}
            </span>
          </div>
          <h3 className="font-display text-lg font-bold text-[var(--text-main)]">{item.name}</h3>
          <p className="font-editorial italic text-sm text-[var(--accent-bright)] mt-0.5">
            {item.motto}
          </p>
          <p className="font-body text-xs text-[var(--text-muted)] mt-2 leading-relaxed">
            {item.tagline}
          </p>
        </div>

        <button
          type="button"
          onClick={() => setThemeId(item.id)}
          aria-pressed={active}
          className={`mt-4 w-full py-2 rounded-full font-display text-[10px] font-bold uppercase tracking-[0.14em] border transition ${
            active
              ? "bg-[var(--primary-cta)] text-[var(--primary-cta-text)] border-transparent"
              : "border-[var(--border-hair)] text-[var(--text-main)] hover:border-[var(--accent-bright)]"
          }`}
        >
          {active ? "Active theme" : `Use ${item.name}`}
        </button>
      </div>
    );
  };

  return (
    <section
      id="themes-preview"
      className="relative z-20 px-4 sm:px-8 lg:px-14 py-16 lg:py-24"
    >
      <div className="max-w-[1380px] mx-auto space-y-12">
        <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
          <div>
            <span className="inline-flex items-center gap-1.5 font-display text-[11px] uppercase tracking-[0.24em] text-[var(--accent)]">
              <Palette className="w-3.5 h-3.5" aria-hidden="true" />
              Token-driven themes
            </span>
            <h2 className="font-display text-3xl sm:text-4xl font-bold text-[var(--text-main)] mt-1">
              Pick Your Study Atmosphere
            </h2>
          </div>
          <p className="font-editorial italic text-lg text-[var(--text-muted)] max-w-md">
            Every theme is a single token file — colors, fonts, motto, watermark, and particles
            switch instantly with zero component changes.
          </p>
        </div>

        {/* Core Themes */}
        <div>
          <h3 className="font-display text-xs uppercase tracking-[0.2em] text-[var(--text-muted)] mb-4">
            Built-in core themes
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
            {coreThemes.map(renderCard)}
          </div>
        </div>

        {/* Optional Removable Pack */}
        {optionalPacks.map((pack) => (
          <div
            key={pack.id}
            className="rounded-2xl border border-[var(--border-hair)] bg-[var(--bg-deep)]/65 p-6 sm:p-8"
          >
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
              <div>
                <div className="font-display text-[10px] uppercase tracking-[0.22em] text-[var(--accent)]">
                  Optional removable pack · {pack.id}
                </div>
                <h3 className="font-display text-2xl font-bold text-[var(--text-main)] mt-1">
                  {pack.label}
                </h3>
                <p className="text-xs text-[var(--text-muted)] mt-1 max-w-2xl">
                  {pack.description}
                </p>
              </div>
              {pack.sortingQuiz && (
                <button
                  type="button"
                  onClick={startQuiz}
                  className="inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-full font-display text-xs font-semibold uppercase tracking-[0.12em] bg-[var(--primary-cta)] text-[var(--primary-cta-text)] hover:brightness-110 transition shrink-0"
                >
                  <Sparkles className="w-3.5 h-3.5" aria-hidden="true" />
                  Take Theme Quiz
                </button>
              )}
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
              {pack.themes.map(renderCard)}
            </div>
          </div>
        ))}
      </div>

      {/* Accessible Sorting Quiz Modal */}
      {quizOpen && sortingQuiz && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="sorting-modal-title"
          className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/75 backdrop-blur-md"
          onClick={(e) => {
            if (e.target === e.currentTarget) setQuizOpen(false);
          }}
        >
          <div className="relative w-full max-w-lg vellum-surface rounded-2xl p-6 sm:p-8 shadow-2xl border border-black/20 text-[var(--ink)] text-center">
            <button
              ref={closeBtnRef}
              type="button"
              onClick={() => setQuizOpen(false)}
              aria-label="Close theme quiz"
              className="absolute top-4 right-4 w-8 h-8 rounded-full border border-black/20 flex items-center justify-center hover:bg-black/10 transition"
            >
              <X className="w-4 h-4" />
            </button>

            <div className="wax-seal w-12 h-12 rounded-full mx-auto mb-3 flex items-center justify-center font-display text-lg font-bold text-amber-50">
              S
            </div>
            <div className="font-display text-[10px] uppercase tracking-[0.22em] text-[var(--ink-soft)] font-bold">
              Theme Matcher Quiz
            </div>
            <h3 id="sorting-modal-title" className="font-display text-2xl font-bold mt-1 mb-5">
              Find Your Study Sanctuary
            </h3>

            {winnerId ? (
              <div className="space-y-4">
                <div className="p-5 rounded-xl bg-black/5 border border-black/15">
                  <div className="text-[10px] font-display uppercase tracking-[0.2em] text-[var(--ink-soft)] font-bold">
                    Matched Theme
                  </div>
                  <div className="font-display text-2xl font-bold text-[var(--ink)] mt-1">
                    {optionalPacks[0]?.themes.find((t) => t.id === winnerId)?.name ?? winnerId}
                  </div>
                  <p className="font-editorial italic text-base text-[var(--ink-soft)] mt-1">
                    Applied live across Samjho.
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => setQuizOpen(false)}
                  className="px-6 py-2.5 rounded-full bg-[var(--ink)] text-[var(--vellum)] font-display text-xs font-bold uppercase tracking-wider"
                >
                  Start studying
                </button>
              </div>
            ) : (
              <div className="space-y-4">
                <div className="text-[11px] font-display uppercase tracking-widest text-[var(--ink-soft)]">
                  Question {quizIndex + 1} of {sortingQuiz.length}
                </div>
                <p className="font-editorial text-xl font-bold text-[var(--ink)]">
                  {sortingQuiz[quizIndex].prompt}
                </p>
                <div className="grid gap-2 text-left">
                  {sortingQuiz[quizIndex].options.map((opt) => (
                    <button
                      key={opt.label}
                      type="button"
                      onClick={() => answerQuiz(opt.themeId)}
                      className="px-4 py-2.5 rounded-xl border border-black/20 bg-white/50 hover:bg-[var(--ink)] hover:text-[var(--vellum)] transition text-xs font-body font-semibold"
                    >
                      {opt.label}
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </section>
  );
}
