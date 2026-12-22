"use client";

import { useTheme } from "@/components/providers/ThemeProvider";

export function Footer() {
  const { theme } = useTheme();

  return (
    <footer className="relative z-20 vellum-surface px-4 sm:px-8 lg:px-14 py-14 border-t border-black/10">
      <div className="max-w-[1380px] mx-auto">
        <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-8 pb-10 border-b border-black/15">
          <blockquote className="max-w-xl">
            <p className="font-editorial italic text-2xl sm:text-3xl text-[var(--ink)] leading-snug">
              “Understand one idea deeply, and the whole chapter stops feeling heavy.”
            </p>
            <footer className="font-display text-[11px] uppercase tracking-[0.22em] text-[var(--ink-soft)] mt-2.5">
              Samjho · Open Source · Free · No Ads
            </footer>
          </blockquote>
          <div className="text-sm text-[var(--ink-soft)] max-w-sm space-y-1.5">
            <p className="font-semibold text-[var(--ink)]">Built for students first.</p>
            <p>
              MIT licensed, privacy-first, and source-grounded. No subscriptions, no trackers, no
              unofficial scraping.
            </p>
          </div>
        </div>

        <div className="pt-8 grid grid-cols-1 md:grid-cols-3 gap-6 items-center">
          <div>
            <div className="font-display text-[10px] uppercase tracking-[0.22em] text-[var(--ink-soft)] font-bold mb-2">
              Active Theme Tokens · {theme.name}
            </div>
            <div className="flex items-center gap-2">
              {theme.swatches.map((hex) => (
                <span
                  key={hex}
                  title={hex}
                  className="w-7 h-7 rounded-md border border-black/20 shadow-sm"
                  style={{ backgroundColor: hex }}
                />
              ))}
            </div>
          </div>

          <div>
            <div className="font-display text-[10px] uppercase tracking-[0.22em] text-[var(--ink-soft)] font-bold mb-2">
              Typography Triad
            </div>
            <div className="flex items-baseline gap-4 text-[var(--ink)]">
              <span className="font-display text-lg font-bold">Cinzel</span>
              <span className="font-editorial italic text-xl font-semibold">Cormorant</span>
              <span className="font-body text-sm">Lora</span>
            </div>
          </div>

          <div className="md:text-right text-xs text-[var(--ink-soft)] space-y-1">
            <div>
              <a
                href="https://github.com/serenshreya/Samjho"
                target="_blank"
                rel="noreferrer"
                className="font-semibold text-[var(--ink)] underline underline-offset-4 hover:opacity-75"
              >
                GitHub · serenshreya/Samjho
              </a>
            </div>
            <div>Phase 1 Preview · Open-source MIT License</div>
          </div>
        </div>
      </div>
    </footer>
  );
}
