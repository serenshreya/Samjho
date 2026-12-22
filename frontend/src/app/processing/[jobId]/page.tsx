"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { AlertCircle, CheckCircle2, FileUp, Loader2, RotateCw } from "lucide-react";

import { FloatingNav } from "@/components/layout/FloatingNav";
import { ParticlesCanvas } from "@/components/ui/ParticlesCanvas";
import {
  JobApiError,
  getJob,
  mapJobError,
  retryJob,
  submitTranscriptFallback,
  waitForJobCompletion,
  type JobResponseDTO,
  type JobStatus,
} from "@/lib/jobs-client";

const ORDERED_STAGES: { status: JobStatus; label: string }[] = [
  { status: "QUEUED", label: "Queued in archive" },
  { status: "VALIDATING", label: "Checking URL, SSRF & file safety" },
  { status: "EXTRACTING", label: "Extracting source text" },
  { status: "CHUNKING", label: "Splitting into cited chunks" },
  { status: "EMBEDDING", label: "Embedding chunks (768-dim)" },
  { status: "GENERATING", label: "Generating structured notes" },
  { status: "VERIFYING", label: "Verifying citations against source" },
  { status: "COMPLETED", label: "Ready in study workspace" },
];

export default function ProcessingPage() {
  const params = useParams<{ jobId: string }>();
  const router = useRouter();
  const jobId = params?.jobId;

  const [job, setJob] = useState<JobResponseDTO | null>(null);
  const [statusLabel, setStatusLabel] = useState("Connecting to processing stream...");
  const [errorState, setErrorState] = useState<{ error: string; hint?: string } | null>(null);
  const [transcriptInput, setTranscriptInput] = useState("");
  const abortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    if (!jobId) return;
    const controller = new AbortController();
    abortRef.current = controller;

    async function run() {
      try {
        const initial = await getJob(jobId, { signal: controller.signal });
        setJob(initial);
        setStatusLabel(`${initial.progress_pct}% · ${initial.stage_message}`);

        if (initial.status === "COMPLETED") {
          router.replace(`/study/${jobId}`);
          return;
        }
        if (initial.status === "NEEDS_USER_TRANSCRIPT" || initial.status === "FAILED") {
          const mapped = mapJobError(
            initial.error_code ?? (initial.status === "NEEDS_USER_TRANSCRIPT" ? "TRANSCRIPT_UNAVAILABLE" : "NETWORK_ERROR"),
            initial.error_message,
            initial.error_hint,
          );
          setErrorState({ error: mapped.error, hint: mapped.hint });
          return;
        }

        const final = await waitForJobCompletion(jobId, {
          signal: controller.signal,
          lastEventSeq: initial.last_event_seq,
          onProgress: (ev) => {
            setStatusLabel(`${ev.progress_pct}% · ${ev.message}`);
            setJob((prev) =>
              prev
                ? {
                    ...prev,
                    status: ev.status,
                    progress_pct: ev.progress_pct,
                    stage_message: ev.message,
                  }
                : prev,
            );
          },
        });
        setJob(final);
        if (final.status === "COMPLETED") {
          router.replace(`/study/${jobId}`);
          return;
        }
        const mapped = mapJobError(
          final.error_code ?? (final.status === "NEEDS_USER_TRANSCRIPT" ? "TRANSCRIPT_UNAVAILABLE" : "NETWORK_ERROR"),
          final.error_message,
          final.error_hint,
        );
        setErrorState({ error: mapped.error, hint: mapped.hint });
      } catch (err) {
        if (err instanceof DOMException && err.name === "AbortError") return;
        const mapped = err instanceof JobApiError ? err.mapped : mapJobError("NETWORK_ERROR");
        setErrorState({ error: mapped.error, hint: mapped.hint });
      }
    }

    void run();
    return () => controller.abort();
  }, [jobId, router]);

  const handleTranscriptSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!jobId || transcriptInput.trim().length < 20) return;
    setErrorState(null);
    setStatusLabel("Resuming with your transcript...");
    try {
      await submitTranscriptFallback(jobId, { transcriptText: transcriptInput, format: "txt" });
      const final = await waitForJobCompletion(jobId, {
        onProgress: (ev) => setStatusLabel(`${ev.progress_pct}% · ${ev.message}`),
      });
      setJob(final);
      if (final.status === "COMPLETED") router.replace(`/study/${jobId}`);
    } catch (err) {
      const mapped = err instanceof JobApiError ? err.mapped : mapJobError("NETWORK_ERROR");
      setErrorState({ error: mapped.error, hint: mapped.hint });
    }
  };

  const handleRetry = async () => {
    if (!jobId) return;
    setErrorState(null);
    try {
      await retryJob(jobId);
      const final = await waitForJobCompletion(jobId, {
        onProgress: (ev) => setStatusLabel(`${ev.progress_pct}% · ${ev.message}`),
      });
      setJob(final);
      if (final.status === "COMPLETED") router.replace(`/study/${jobId}`);
    } catch (err) {
      const mapped = err instanceof JobApiError ? err.mapped : mapJobError("NETWORK_ERROR");
      setErrorState({ error: mapped.error, hint: mapped.hint });
    }
  };

  const currentIdx = Math.max(
    0,
    ORDERED_STAGES.findIndex((s) => s.status === job?.status),
  );

  return (
    <div className="stage-bg relative min-h-screen">
      <ParticlesCanvas />
      <FloatingNav />

      <main className="relative z-10 max-w-2xl mx-auto px-4 py-16">
        <div className="rounded-2xl vellum-surface p-6 sm:p-10 shadow-2xl border border-black/15 text-[var(--ink)]">
          <div className="text-center mb-8">
            {!errorState && (
              <Loader2
                className="w-10 h-10 animate-spin text-[var(--ink)] mx-auto mb-3"
                aria-hidden="true"
              />
            )}
            <div className="font-display text-[10px] uppercase tracking-[0.24em] text-[var(--ink-soft)] font-bold">
              Brewing Notes · Honest Progress
            </div>
            <h1 className="font-display text-2xl sm:text-3xl font-bold mt-1">
              {job?.status === "NEEDS_USER_TRANSCRIPT"
                ? "Transcript Needed"
                : errorState
                  ? "Paused With Error"
                  : "Swirling the Pensieve..."}
            </h1>
            <p className="text-sm text-[var(--ink-soft)] mt-2">{statusLabel}</p>
          </div>

          <ol className="space-y-2.5 text-sm border-y border-black/15 py-5 mb-6">
            {ORDERED_STAGES.map((stage, idx) => {
              const done = idx < currentIdx || job?.status === "COMPLETED";
              const active = idx === currentIdx && !errorState;
              return (
                <li
                  key={stage.status}
                  className={`flex items-center gap-2.5 ${
                    done
                      ? "text-[var(--ink)] font-semibold"
                      : active
                        ? "text-[var(--ink)] font-bold"
                        : "text-[var(--ink-soft)]/70"
                  }`}
                >
                  <CheckCircle2
                    className={`w-4 h-4 shrink-0 ${done ? "opacity-100" : "opacity-25"}`}
                    aria-hidden="true"
                  />
                  <span>{stage.label}</span>
                </li>
              );
            })}
          </ol>

          {errorState && (
            <div role="alert" className="space-y-4">
              <div className="rounded-xl border border-red-900/30 bg-red-900/10 p-4 text-sm flex items-start gap-2.5">
                <AlertCircle className="w-4 h-4 shrink-0 mt-0.5 text-red-900" aria-hidden="true" />
                <div>
                  <p className="font-bold text-red-950">{errorState.error}</p>
                  {errorState.hint && <p className="text-xs text-red-900/90 mt-1">{errorState.hint}</p>}
                </div>
              </div>

              {job?.status === "NEEDS_USER_TRANSCRIPT" ? (
                <form onSubmit={handleTranscriptSubmit} className="space-y-3">
                  <label htmlFor="fallback-transcript" className="block font-display text-xs uppercase font-bold">
                    Paste lecture transcript
                  </label>
                  <textarea
                    id="fallback-transcript"
                    rows={5}
                    value={transcriptInput}
                    onChange={(e) => setTranscriptInput(e.target.value)}
                    placeholder="Paste transcript text here (your YouTube URL & language are preserved)..."
                    className="w-full rounded-xl border border-black/25 bg-white/70 p-3 text-sm outline-none"
                  />
                  <button
                    type="submit"
                    className="inline-flex items-center gap-2 px-5 py-2.5 rounded-full bg-[var(--ink)] text-[var(--vellum)] font-display text-xs font-bold uppercase tracking-wider"
                  >
                    <FileUp className="w-3.5 h-3.5" aria-hidden="true" />
                    Continue with transcript
                  </button>
                </form>
              ) : (
                <div className="flex flex-wrap gap-3">
                  <button
                    type="button"
                    onClick={() => void handleRetry()}
                    className="inline-flex items-center gap-2 px-5 py-2.5 rounded-full bg-[var(--ink)] text-[var(--vellum)] font-display text-xs font-bold uppercase tracking-wider"
                  >
                    <RotateCw className="w-3.5 h-3.5" aria-hidden="true" />
                    Retry
                  </button>
                  <Link
                    href="/"
                    className="inline-flex items-center px-5 py-2.5 rounded-full border border-black/25 font-display text-xs font-bold uppercase tracking-wider"
                  >
                    Back to Home
                  </Link>
                </div>
              )}
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
