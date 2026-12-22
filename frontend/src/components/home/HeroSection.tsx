"use client";

import { ArrowRight, GitBranch, PenLine, Sparkles } from "lucide-react";

import { useTheme } from "@/components/providers/ThemeProvider";
import { FlipFlashcard } from "@/components/ui/FlipFlashcard";
import { TiltCard } from "@/components/ui/TiltCard";
import { coreThemes, optionalPacks } from "@/themes/registry";

export type PreviewTab = "research" | "revision" | "flowchart" | "flashcards";

interface HeroSectionProps {
  onSelectPreviewTab: (tab: PreviewTab) => void;
}

export function HeroSection({ onSelectPreviewTab }: HeroSectionProps) {
  const { theme, setThemeId } = useTheme();
  const quickThemes = [
    ...coreThemes,
    ...(optionalPacks[0]?.themes.slice(0, 2) ?? []),
  ];

  const jumpToTab = (tab: PreviewTab) => {
    onSelectPreviewTab(tab);
    document.getElementById("try-samjho")?.scrollIntoView({ behavior: "smooth" });
  };

  return (
    <section
      id="top"
      className="relative z-10 min-h-[88vh] w-full flex flex-col justify-center overflow-hidden px-4 sm:px-8 lg:px-14 pt-8 pb-16"
    >
      {/* Oversized cropped background watermark */}
      <div
        aria-hidden="true"
        className="absolute inset-0 flex items-center justify-center overflow-hidden pointer-events-none"
      >
        <div className="watermark-hero text-[22vw] sm:text-[18vw] lg:text-[15.5vw] -translate-y-12 transition-colors duration-700">
          {theme.watermark}
        </div>
      </div>

      <div className="relative z-20 max-w-[1380px] w-full mx-auto grid grid-cols-1 lg:grid-cols-12 gap-12 lg:gap-6 items-center">
        {/* Left editorial column */}
        <div className="lg:col-span-5 text-center lg:text-left space-y-5">
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full border border-[var(--border-hair)] bg-[var(--accent-dim)] backdrop-blur-sm">
            <Sparkles className="w-3.5 h-3.5 text-[var(--accent-bright)]" aria-hidden="true" />
            <span className="font-display text-[10px] uppercase tracking-[0.2em] text-[var(--accent-bright)]">
              {theme.motto}
            </span>
          </div>

          <h1 className="leading-[0.98]">
            <span className="block font-display text-4xl sm:text-5xl xl:text-6xl font-bold tracking-tight text-[var(--text-main)]">
              Lecture in.
            </span>
            <span className="block font-editorial italic font-semibold text-5xl sm:text-7xl xl:text-[78px] text-[var(--accent-bright)] -mt-1">
              Samajh out.
            </span>
          </h1>

          <p className="font-body text-sm sm:text-base text-[var(--text-muted)] max-w-md mx-auto lg:mx-0 leading-relaxed">
            Turn lectures, links, and PDFs into clear exam notes, revision sheets, flowcharts, and
            flashcards — in <strong>Hinglish</strong>, English, or Hindi. Free, open source, and no
            sign-up needed for your first try.
          </p>

          <div className="flex flex-wrap items-center justify-center lg:justify-start gap-3 pt-1">
            <a
              href="#try-samjho"
              className="inline-flex items-center gap-2 px-6 py-3 rounded-full font-display text-xs font-semibold uppercase tracking-[0.14em] bg-[var(--primary-cta)] text-[var(--primary-cta-text)] hover:brightness-110 transition shadow-xl"
            >
              Make notes free
              <ArrowRight className="w-3.5 h-3.5" aria-hidden="true" />
            </a>
            <a
              href="#themes-preview"
              className="inline-flex items-center px-5 py-3 rounded-full font-display text-xs uppercase tracking-[0.14em] border border-[var(--border-hair)] text-[var(--text-main)] hover:border-[var(--accent-bright)] transition"
            >
              Explore themes
            </a>
          </div>

          {/* 3-step micro strip */}
          <p className="text-xs text-[var(--text-muted)] pt-1">
            <span className="text-[var(--accent-bright)] font-semibold">1.</span> Paste or upload ·{" "}
            <span className="text-[var(--accent-bright)] font-semibold">2.</span> Pick language ·{" "}
            <span className="text-[var(--accent-bright)] font-semibold">3.</span> Press Make notes
          </p>

          {/* Quick theme switcher */}
          <div className="pt-3">
            <div className="text-[10px] uppercase tracking-[0.22em] text-[var(--text-muted)] mb-2">
              Switch vibe
            </div>
            <div className="flex flex-wrap justify-center lg:justify-start gap-2">
              {quickThemes.map((t) => {
                const active = t.id === theme.id;
                return (
                  <button
                    key={t.id}
                    type="button"
                    onClick={() => setThemeId(t.id)}
                    aria-pressed={active}
                    className={`px-3 py-1 rounded-full text-[10px] font-display uppercase tracking-wider border transition ${
                      active
                        ? "border-[var(--accent-bright)] bg-[var(--accent-dim)] text-[var(--accent-bright)]"
                        : "border-[var(--border-hair)] text-[var(--text-muted)] hover:text-[var(--text-main)] hover:border-[var(--accent)]"
                    }`}
                  >
                    {t.name}
                  </button>
                );
              })}
            </div>
          </div>
        </div>

        {/* Right 4 floating interactive cards */}
        <div className="lg:col-span-7 perspective-stage">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-5 max-w-[660px] mx-auto relative">
            {/* 1. Research Paper */}
            <TiltCard className="bob-1">
              <button
                type="button"
                onClick={() => jumpToTab("research")}
                className="relative w-full text-left rounded-xl p-5 border border-[var(--border-hair)] bg-[var(--bg-surface)]/92 backdrop-blur-md cursor-pointer min-h-[196px] flex flex-col justify-between shadow-2xl hover:border-[var(--accent-bright)] transition"
              >
                <span className="corner-brass c-tl" aria-hidden="true" />
                <span className="corner-brass c-tr" aria-hidden="true" />
                <span className="corner-brass c-bl" aria-hidden="true" />
                <span className="corner-brass c-br" aria-hidden="true" />
                <span className="washi-tape" aria-hidden="true" />
                <div>
                  <div className="text-[10px] font-display uppercase tracking-[0.22em] text-[var(--accent)]">
                    Detailed Notes
                  </div>
                  <h2 className="font-display text-lg font-bold text-[var(--text-main)] mt-1">
                    Research Paper
                  </h2>
                  <p className="font-editorial italic text-base text-[var(--text-muted)] mt-1 leading-snug">
                    Dense PDFs and arXiv papers distilled with page citations.
                  </p>
                </div>
                <div className="flex items-center justify-between pt-3 border-t border-[var(--border-hair)] w-full">
                  <span className="text-[11px] font-display uppercase tracking-wider text-[var(--accent-bright)]">
                    Preview notes
                  </span>
                  <span className="wax-seal w-7 h-7 rounded-full flex items-center justify-center font-display text-[10px] text-amber-50 font-bold">
                    R
                  </span>
                </div>
              </button>
            </TiltCard>

            {/* 2. Revision Sheet */}
            <TiltCard className="bob-2 sm:mt-6">
              <button
                type="button"
                onClick={() => jumpToTab("revision")}
                className="vellum-surface relative w-full text-left rounded-xl p-5 border border-black/15 cursor-pointer min-h-[196px] flex flex-col justify-between shadow-2xl hover:brightness-[1.02] transition"
              >
                <span
                  className="washi-tape"
                  style={{ transform: "translateX(-50%) rotate(3deg)" }}
                  aria-hidden="true"
                />
                <div>
                  <div className="text-[10px] font-display font-bold uppercase tracking-[0.2em] text-[var(--ink-soft)]">
                    Exam Ready
                  </div>
                  <h2 className="font-display text-lg font-bold text-[var(--ink)] mt-1">
                    Revision Sheet
                  </h2>
                  <ul className="mt-2 space-y-1 text-xs font-editorial font-semibold text-[var(--ink)]/90">
                    <li>• Core rules &amp; proofs</li>
                    <li>• High-yield 2 / 5 / 10 mark hooks</li>
                    <li>• 2-minute recall check</li>
                  </ul>
                </div>
                <div className="flex items-center justify-between pt-3 border-t border-black/15 w-full">
                  <span className="text-[11px] font-display font-bold uppercase tracking-wider text-[var(--ink)]">
                    Open sheet
                  </span>
                  <PenLine className="w-4 h-4 text-[var(--ink-soft)]" aria-hidden="true" />
                </div>
              </button>
            </TiltCard>

            {/* 3. Flowchart */}
            <TiltCard className="bob-3 sm:-mt-3">
              <button
                type="button"
                onClick={() => jumpToTab("flowchart")}
                className="relative w-full text-left rounded-xl p-5 border border-[var(--border-hair)] bg-[var(--bg-surface)]/92 backdrop-blur-md cursor-pointer min-h-[196px] flex flex-col justify-between shadow-2xl hover:border-[var(--accent-bright)] transition"
              >
                <span className="corner-brass c-tl" aria-hidden="true" />
                <span className="corner-brass c-br" aria-hidden="true" />
                <div>
                  <div className="text-[10px] font-display uppercase tracking-[0.22em] text-[var(--accent)]">
                    Visual Map
                  </div>
                  <h2 className="font-display text-lg font-bold text-[var(--text-main)] mt-1">
                    Flowchart
                  </h2>
                  <svg viewBox="0 0 180 54" className="w-full h-auto mt-2" aria-hidden="true">
                    <line
                      x1="25"
                      y1="27"
                      x2="90"
                      y2="12"
                      stroke="var(--accent)"
                      strokeWidth="1.2"
                      strokeDasharray="3 2"
                    />
                    <line x1="25" y1="27" x2="90" y2="42" stroke="var(--accent)" strokeWidth="1.2" />
                    <line x1="90" y1="12" x2="155" y2="27" stroke="var(--accent)" strokeWidth="1.2" />
                    <line
                      x1="90"
                      y1="42"
                      x2="155"
                      y2="27"
                      stroke="var(--accent)"
                      strokeWidth="1.2"
                      strokeDasharray="3 2"
                    />
                    <circle
                      cx="25"
                      cy="27"
                      r="6"
                      fill="var(--bg-deep)"
                      stroke="var(--accent-bright)"
                      strokeWidth="1.5"
                    />
                    <rect
                      x="78"
                      y="5"
                      width="24"
                      height="14"
                      rx="3"
                      fill="var(--accent-dim)"
                      stroke="var(--accent)"
                      strokeWidth="1.2"
                    />
                    <rect
                      x="78"
                      y="35"
                      width="24"
                      height="14"
                      rx="3"
                      fill="var(--accent-dim)"
                      stroke="var(--accent)"
                      strokeWidth="1.2"
                    />
                    <polygon points="155,18 164,27 155,36 146,27" fill="var(--accent-bright)" />
                  </svg>
                </div>
                <div className="flex items-center justify-between pt-3 border-t border-[var(--border-hair)] w-full">
                  <span className="text-[11px] font-display uppercase tracking-wider text-[var(--accent-bright)]">
                    Trace map
                  </span>
                  <GitBranch className="w-4 h-4 text-[var(--accent)]" aria-hidden="true" />
                </div>
              </button>
            </TiltCard>

            {/* 4. Flip Flashcards */}
            <TiltCard className="bob-4 sm:mt-2">
              <FlipFlashcard
                eyebrow="Active Recall"
                question="Why does active recall beat re-reading?"
                answer="Pulling an idea from memory strengthens neural retrieval paths far more than passively reading highlights."
                counterLabel="1 / 4"
              />
            </TiltCard>
          </div>
        </div>
      </div>
    </section>
  );
}
