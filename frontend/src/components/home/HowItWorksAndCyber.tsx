import { ShieldCheck } from "lucide-react";

import { NOTE_STYLES } from "@/lib/study-meta";

const OSI_PREVIEW = [
  { layer: "L7", name: "Application", note: "Input validation, SSRF, XSS, prompt-injection defence" },
  { layer: "L5–L6", name: "Session & TLS", note: "TLS 1.3, HTTP-only cookies, CSRF & safe encoding" },
  { layer: "L4", name: "Transport", note: "Connection caps, request timeouts, rate limiting" },
  { layer: "L1–L3", name: "Host Layers", note: "Managed primarily by hosting provider infrastructure" },
];

export function HowItWorksAndCyber() {
  return (
    <>
      {/* Torn paper transition */}
      <div className="relative z-20 -mb-1" aria-hidden="true">
        <svg viewBox="0 0 1440 54" preserveAspectRatio="none" className="block w-full h-12">
          <path
            d="M0,54 L0,22 C120,42 240,8 360,24 C480,40 600,10 720,26 C840,42 960,6 1080,22 C1200,38 1320,12 1440,26 L1440,54 Z"
            fill="var(--vellum)"
          />
        </svg>
      </div>

      {/* Note Styles — Accurate Origins */}
      <section
        id="how-it-works"
        className="relative z-20 vellum-surface px-4 sm:px-8 lg:px-14 py-20"
      >
        <div className="max-w-[1380px] mx-auto">
          <div className="max-w-2xl mb-10">
            <span className="font-display text-[11px] uppercase tracking-[0.24em] text-[var(--ink-soft)] font-bold">
              Six honest study methods
            </span>
            <h2 className="font-display text-3xl sm:text-4xl font-bold text-[var(--ink)] mt-1">
              Note Styles With Real Origins
            </h2>
            <p className="font-body text-sm text-[var(--ink-soft)] mt-2 leading-relaxed">
              Every study method in Samjho credits its actual origin clearly — no made-up science.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {NOTE_STYLES.map((style) => (
              <article
                key={style.id}
                className="relative rounded-xl border border-black/15 bg-white/45 p-5 shadow-sm"
              >
                <span className="washi-tape" aria-hidden="true" />
                <h3 className="font-display text-lg font-bold text-[var(--ink)] mt-1">
                  {style.label}
                </h3>
                <p className="font-body text-sm text-[var(--ink)]/90 mt-2 leading-relaxed">
                  {style.summary}
                </p>
                <p className="font-editorial italic text-sm text-[var(--ink-soft)] mt-3 pt-3 border-t border-black/10">
                  {style.origin}
                </p>
              </article>
            ))}
          </div>
        </div>
      </section>

      {/* Cyber Lab Defensive Preview */}
      <section
        id="cyber-preview"
        className="relative z-20 px-4 sm:px-8 lg:px-14 py-16 lg:py-24"
      >
        <div className="max-w-[1380px] mx-auto rounded-2xl border border-[var(--border-hair)] bg-[var(--bg-surface)]/88 p-6 sm:p-10">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
            <div className="lg:col-span-5 space-y-3">
              <span className="inline-flex items-center gap-1.5 font-display text-[11px] uppercase tracking-[0.22em] text-[var(--accent)]">
                <ShieldCheck className="w-4 h-4" aria-hidden="true" />
                Cyber Lab · Defence Only
              </span>
              <h2 className="font-display text-3xl font-bold text-[var(--text-main)]">
                Security Reasoned Through the OSI Model
              </h2>
              <p className="font-body text-sm text-[var(--text-muted)] leading-relaxed">
                Samjho includes a defensive security lab with interactive lessons on OSI layers,
                phishing detection, and web attacks — built strictly for learning and protection.
              </p>
            </div>

            <div className="lg:col-span-7 grid grid-cols-1 sm:grid-cols-2 gap-3">
              {OSI_PREVIEW.map((item) => (
                <div
                  key={item.layer}
                  className="rounded-xl border border-[var(--border-hair)] bg-[var(--bg-deep)]/80 p-4"
                >
                  <div className="font-display text-xs font-bold uppercase tracking-wider text-[var(--accent-bright)]">
                    {item.layer} · {item.name}
                  </div>
                  <p className="text-xs text-[var(--text-muted)] mt-1.5 leading-relaxed">
                    {item.note}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>
    </>
  );
}
