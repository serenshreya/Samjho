"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { AlertTriangle, Download, HelpCircle, Trash2 } from "lucide-react";

import { FloatingNav } from "@/components/layout/FloatingNav";
import { FlipFlashcard } from "@/components/ui/FlipFlashcard";
import { ParticlesCanvas } from "@/components/ui/ParticlesCanvas";
import {
  JobApiError,
  deleteSource,
  exportStudySet,
  getStudySet,
  simplifyText,
  type StudySetPayload,
} from "@/lib/jobs-client";
import { formatCitationLabel, sanitizeMermaidSource } from "@/lib/sanitize";

type WorkspaceTab = "notes" | "revision" | "flowchart" | "flashcards";

export default function StudyWorkspacePage() {
  const params = useParams<{ setId: string }>();
  const router = useRouter();
  const setId = params?.setId;

  const [data, setData] = useState<StudySetPayload | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tab, setTab] = useState<WorkspaceTab>("notes");
  const [simplified, setSimplified] = useState<string | null>(null);
  const [simplifying, setSimplifying] = useState(false);
  const [exporting, setExporting] = useState<"pdf" | "docx" | null>(null);

  useEffect(() => {
    if (!setId) return;
    let active = true;
    void getStudySet(setId)
      .then((payload) => {
        if (active) setData(payload);
      })
      .catch((err) => {
        if (!active) return;
        setError(err instanceof JobApiError ? err.mapped.error : "Could not load study notes.");
      });
    return () => {
      active = false;
    };
  }, [setId]);

  const handleSimplify = async (text: string) => {
    if (!setId || !data) return;
    setSimplifying(true);
    setSimplified(null);
    try {
      const res = await simplifyText(setId, text, data.job.language);
      setSimplified(res);
    } catch (err) {
      setError(err instanceof JobApiError ? err.mapped.error : "Could not simplify paragraph.");
    } finally {
      setSimplifying(false);
    }
  };

  const handleExport = async (format: "pdf" | "docx") => {
    if (!setId) return;
    setExporting(format);
    try {
      const blob = await exportStudySet(setId, format);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `samjho-notes.${format}`;
      link.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof JobApiError ? err.mapped.error : `Export to ${format} failed.`);
    } finally {
      setExporting(null);
    }
  };

  const handleDelete = async () => {
    if (!data?.source?.id) return;
    try {
      await deleteSource(data.source.id);
      router.push("/");
    } catch {
      setError("Could not delete this upload.");
    }
  };

  const result = data?.job.result;

  return (
    <div className="stage-bg relative min-h-screen">
      <ParticlesCanvas />
      <FloatingNav />

      <main className="relative z-10 max-w-[1380px] mx-auto px-4 sm:px-8 py-10">
        {error && (
          <div
            role="alert"
            className="mb-6 rounded-xl border border-[var(--status-weak)]/60 bg-[var(--status-weak)]/15 p-4 text-sm text-[var(--text-main)]"
          >
            {error}{" "}
            <Link href="/" className="underline ml-2">
              Return Home
            </Link>
          </div>
        )}

        {!data && !error && (
          <p className="text-center text-sm text-[var(--text-muted)] py-16">
            Loading study workspace...
          </p>
        )}

        {data && (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
            {/* Left Source Panel */}
            <aside className="lg:col-span-4 rounded-2xl border border-[var(--border-hair)] bg-[var(--bg-surface)]/90 p-5 space-y-4">
              <div>
                <div className="font-display text-[10px] uppercase tracking-[0.2em] text-[var(--accent)]">
                  Source · Quality {data.source?.quality_score ?? 0}/100
                </div>
                <h2 className="font-display text-lg font-bold text-[var(--text-main)] mt-1 break-words">
                  {data.source?.title ?? data.job.canonical_url}
                </h2>
                <p className="text-xs text-[var(--text-muted)] mt-1">
                  Licence: {data.source?.license ?? "unknown"}
                </p>
              </div>

              {data.source?.source_type !== "youtube" &&
                data.source?.source_type !== "wikipedia" &&
                data.source?.id && (
                  <button
                    type="button"
                    onClick={() => void handleDelete()}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full border border-[var(--status-weak)]/50 text-xs text-[var(--status-weak)] hover:bg-[var(--status-weak)]/15 transition"
                  >
                    <Trash2 className="w-3.5 h-3.5" aria-hidden="true" />
                    Delete upload
                  </button>
                )}

              <div className="max-h-[420px] overflow-y-auto space-y-3 pr-1 border-t border-[var(--border-hair)] pt-3">
                {data.chunks.map((chunk) => (
                  <div
                    key={chunk.id}
                    className="rounded-xl bg-black/20 border border-[var(--border-hair)] p-3 text-xs text-[var(--text-muted)]"
                  >
                    <div className="font-display text-[10px] uppercase text-[var(--accent-bright)] mb-1">
                      {formatCitationLabel(chunk)}
                    </div>
                    <p className="leading-relaxed">{chunk.text}</p>
                  </div>
                ))}
              </div>
            </aside>

            {/* Center Study Artifact Tabs */}
            <section className="lg:col-span-8 rounded-2xl vellum-surface p-6 sm:p-8 shadow-2xl border border-black/15 text-[var(--ink)]">
              <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-black/15 pb-4">
                <div>
                  <span className="font-display text-[10px] uppercase tracking-[0.2em] text-[var(--ink-soft)] font-bold">
                    {data.job.note_style} · {data.job.language.toUpperCase()}
                  </span>
                  <h1 className="font-display text-2xl sm:text-3xl font-bold mt-0.5">
                    {result?.title ?? "Study Notes"}
                  </h1>
                </div>
                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    disabled={exporting !== null}
                    onClick={() => void handleExport("pdf")}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full border border-black/25 text-[11px] font-display font-bold hover:bg-black/10 transition"
                  >
                    <Download className="w-3.5 h-3.5" aria-hidden="true" />
                    {exporting === "pdf" ? "Exporting..." : "PDF"}
                  </button>
                  <button
                    type="button"
                    disabled={exporting !== null}
                    onClick={() => void handleExport("docx")}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full border border-black/25 text-[11px] font-display font-bold hover:bg-black/10 transition"
                  >
                    <Download className="w-3.5 h-3.5" aria-hidden="true" />
                    {exporting === "docx" ? "Exporting..." : "DOCX"}
                  </button>
                </div>
              </div>

              <div role="tablist" aria-label="Study workspace tabs" className="flex flex-wrap gap-1.5 pt-4 pb-5">
                {(["notes", "revision", "flowchart", "flashcards"] as WorkspaceTab[]).map((t) => (
                  <button
                    key={t}
                    type="button"
                    role="tab"
                    aria-selected={tab === t}
                    onClick={() => setTab(t)}
                    className={`px-3.5 py-1.5 rounded-full text-[11px] font-display font-bold capitalize transition ${
                      tab === t
                        ? "bg-[var(--ink)] text-[var(--vellum)]"
                        : "border border-black/25 hover:bg-black/10"
                    }`}
                  >
                    {t}
                  </button>
                ))}
              </div>

              {tab === "notes" && result && (
                <div className="space-y-4">
                  <p className="font-body text-sm leading-relaxed">{result.summary}</p>
                  <button
                    type="button"
                    disabled={simplifying}
                    onClick={() => void handleSimplify(result.summary)}
                    className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full bg-black/10 hover:bg-black/15 text-xs font-display font-bold"
                  >
                    <HelpCircle className="w-3.5 h-3.5" aria-hidden="true" />
                    {simplifying ? "Simplifying..." : "Samajh nahi aaya"}
                  </button>
                  {simplified && (
                    <div className="rounded-xl border border-black/15 bg-white/60 p-4 text-sm font-body">
                      <strong>Simple explanation:</strong> {simplified}
                    </div>
                  )}
                  <ul className="space-y-2.5 text-sm">
                    {result.claims.map((claim) => (
                      <li key={claim.text} className="rounded-xl bg-black/5 p-3">
                        <span>{claim.text}</span>
                        <span className="ml-2 text-[11px] font-display font-bold text-[var(--ink-soft)]">
                          [{claim.citations.map(formatCitationLabel).join(", ")}]
                        </span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {tab === "revision" && result && (
                <ul className="space-y-2.5 text-sm">
                  {result.revision_points.map((pt) => (
                    <li key={pt.text}>
                      • {pt.text}{" "}
                      <span className="text-[11px] font-display font-bold text-[var(--ink-soft)]">
                        [{pt.citations.map(formatCitationLabel).join(", ")}]
                      </span>
                    </li>
                  ))}
                </ul>
              )}

              {tab === "flowchart" && result && (
                <pre className="rounded-xl bg-black/85 text-amber-100 p-4 text-xs overflow-x-auto leading-relaxed">
                  {sanitizeMermaidSource(result.flowchart_mermaid)}
                </pre>
              )}

              {tab === "flashcards" && result && (
                <div className="grid sm:grid-cols-2 gap-4">
                  {result.flashcards.map((card, idx) => (
                    <FlipFlashcard
                      key={card.question}
                      eyebrow="Verified Card"
                      question={card.question}
                      answer={card.answer}
                      counterLabel={`${idx + 1} / ${result.flashcards.length}`}
                    />
                  ))}
                </div>
              )}

              {result && result.unverified_claims.length > 0 && (
                <div className="mt-6 rounded-xl border border-amber-900/30 bg-amber-900/10 p-4 text-xs space-y-1">
                  <div className="inline-flex items-center gap-1.5 font-display font-bold uppercase text-amber-950">
                    <AlertTriangle className="w-3.5 h-3.5" aria-hidden="true" />
                    Verify Against Source ({result.unverified_claims.length})
                  </div>
                  {result.unverified_claims.map((flag) => (
                    <div key={flag}>• {flag}</div>
                  ))}
                </div>
              )}
            </section>
          </div>
        )}
      </main>
    </div>
  );
}
