"use client";

import React, { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { AlertCircle, CheckCircle2, FileUp, Link2, RotateCw, X } from "lucide-react";

import type { PreviewTab } from "@/components/home/HeroSection";
import { useTheme } from "@/components/providers/ThemeProvider";
import { FlipFlashcard } from "@/components/ui/FlipFlashcard";
import {
  JobApiError,
  clearDraft,
  createJob,
  loadDraft,
  mapJobError,
  saveDraft,
  submitTranscriptFallback,
  uploadDocumentSource,
  waitForJobCompletion,
  type JobResponseDTO,
} from "@/lib/jobs-client";
import {
  LANGUAGES,
  NOTE_STYLES,
  PRESET_SAMPLES,
  type LanguageCode,
  type NoteStyleId,
  type PresetSample,
} from "@/lib/study-meta";
import { validateStudyInput, validateUploadFile } from "@/lib/validators";

interface StudyInputEngineProps {
  activeTab: PreviewTab;
  onTabChange: (tab: PreviewTab) => void;
}

const TABS: { id: PreviewTab; label: string }[] = [
  { id: "research", label: "Detailed Notes" },
  { id: "revision", label: "Revision Sheet" },
  { id: "flowchart", label: "Flowchart" },
  { id: "flashcards", label: "Flashcards" },
];

export function StudyInputEngine({ activeTab, onTabChange }: StudyInputEngineProps) {
  const router = useRouter();
  const { themeId } = useTheme();
  const [inputValue, setInputValue] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [language, setLanguage] = useState<LanguageCode>("hinglish");
  const [noteStyle, setNoteStyle] = useState<NoteStyleId>("feynman");
  const [errorState, setErrorState] = useState<{ error: string; hint?: string } | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [activeSample, setActiveSample] = useState<PresetSample>(PRESET_SAMPLES[0]);
  const [previewLabel, setPreviewLabel] = useState<string>(PRESET_SAMPLES[0].label);
  const [awaitingTranscriptJob, setAwaitingTranscriptJob] = useState<JobResponseDTO | null>(null);
  const [liveResult, setLiveResult] = useState<JobResponseDTO | null>(null);

  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const activeAbortRef = useRef<AbortController | null>(null);

  const currentStyleMeta =
    NOTE_STYLES.find((style) => style.id === noteStyle) ?? NOTE_STYLES[0];

  // Hydrate persisted draft (url, language, noteStyle, houseToken) on mount
  useEffect(() => {
    const saved = loadDraft();
    if (saved) {
      setInputValue(saved.url);
      if (LANGUAGES.some((l) => l.code === saved.language)) {
        setLanguage(saved.language as LanguageCode);
      }
      if (NOTE_STYLES.some((s) => s.id === saved.noteStyle)) {
        setNoteStyle(saved.noteStyle as NoteStyleId);
      }
    }
    return () => {
      activeAbortRef.current?.abort();
    };
  }, []);

  // Persist draft until job reaches COMPLETED
  useEffect(() => {
    if (liveResult?.status === "COMPLETED") return;
    if (!inputValue && !awaitingTranscriptJob) return;
    saveDraft({
      url: inputValue,
      language,
      noteStyle,
      houseToken: themeId,
      jobId: awaitingTranscriptJob?.id,
    });
  }, [inputValue, language, noteStyle, themeId, awaitingTranscriptJob, liveResult]);

  const applyJobOutcome = (job: JobResponseDTO) => {
    if (job.status === "COMPLETED") {
      clearDraft();
      setAwaitingTranscriptJob(null);
      setLiveResult(job);
      setErrorState(null);
      setPreviewLabel(job.result?.title ?? job.canonical_url.slice(0, 56));
      setStatusMessage(
        job.cache_hit
          ? "Loaded from verified public source cache."
          : `Verified notes ready (${job.result?.verification_passed_count ?? 0} cited, ${job.result?.verification_flagged_count ?? 0} flagged).`,
      );
      return;
    }

    if (job.status === "NEEDS_USER_TRANSCRIPT") {
      setAwaitingTranscriptJob(job);
      const mapped = mapJobError(
        job.error_code ?? "TRANSCRIPT_UNAVAILABLE",
        job.error_message,
        job.error_hint,
      );
      setErrorState({ error: mapped.error, hint: mapped.hint });
      setStatusMessage(null);
      return;
    }

    const mapped = mapJobError(job.error_code, job.error_message, job.error_hint);
    setErrorState({ error: mapped.error, hint: mapped.hint });
    setStatusMessage(null);
  };

  const handleFileChange = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;
    const check = validateUploadFile(file);
    if (!check.valid) {
      setErrorState({ error: check.error ?? "Invalid file.", hint: check.hint });
      setStatusMessage(null);
      event.target.value = "";
      return;
    }
    setErrorState(null);
    setSelectedFile(file);
    setStatusMessage(`Ready: ${file.name} (${(file.size / 1024 / 1024).toFixed(2)} MB)`);
  };

  const applyPreset = (sample: PresetSample) => {
    setErrorState(null);
    setSelectedFile(null);
    setAwaitingTranscriptJob(null);
    setLiveResult(null);
    setInputValue(sample.url);
    setActiveSample(sample);
    setPreviewLabel(sample.label);
    setStatusMessage(`Loaded sample preview: ${sample.label}`);
  };

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    setErrorState(null);
    setLiveResult(null);

    activeAbortRef.current?.abort();
    const controller = new AbortController();
    activeAbortRef.current = controller;

    // Fallback transcript upload for an existing NEEDS_USER_TRANSCRIPT job
    if (awaitingTranscriptJob && selectedFile) {
      setLoading(true);
      setStatusMessage("Uploading transcript fallback and resuming pipeline...");
      try {
        await submitTranscriptFallback(
          awaitingTranscriptJob.id,
          { file: selectedFile },
          { signal: controller.signal },
        );
        const finalJob = await waitForJobCompletion(awaitingTranscriptJob.id, {
          signal: controller.signal,
          onProgress: (ev) => {
            setStatusMessage(`${ev.progress_pct}% · ${ev.message}`);
          },
        });
        applyJobOutcome(finalJob);
      } catch (err) {
        if (err instanceof DOMException && err.name === "AbortError") return;
        const mapped =
          err instanceof JobApiError ? err.mapped : mapJobError("NETWORK_ERROR");
        setErrorState({ error: mapped.error, hint: mapped.hint });
        setStatusMessage(null);
      } finally {
        setLoading(false);
      }
      return;
    }

    if (!selectedFile) {
      const check = validateStudyInput(inputValue);
      if (!check.valid) {
        setErrorState({ error: check.error ?? "Check your input.", hint: check.hint });
        setStatusMessage(null);
        return;
      }
    }

    // Preserve draft before initiating transport request
    saveDraft({
      url: inputValue,
      language,
      noteStyle,
      houseToken: themeId,
    });

    setLoading(true);
    setStatusMessage("Validating link and queuing job...");

    try {
      const trimmed = inputValue.trim();
      const looksLikeUrl = /^https?:\/\//i.test(trimmed);

      if (selectedFile) {
        const uploadedJob = await uploadDocumentSource(
          selectedFile,
          { language, noteStyle, outputProfile: "standard" },
          { signal: controller.signal },
        );
        router.push(`/processing/${uploadedJob.id}`);
        return;
      }

      if (!looksLikeUrl) {
        const matched = PRESET_SAMPLES.find(
          (s) =>
            trimmed.toLowerCase().includes(s.id.replace("-", " ")) ||
            trimmed.includes(s.url),
        );
        if (matched) {
          setActiveSample(matched);
          setPreviewLabel(matched.label);
        } else {
          setPreviewLabel(trimmed.slice(0, 56));
        }
        setStatusMessage(
          "Sample preview updated below. Paste a Wikipedia/YouTube URL or upload a PDF/DOCX/PPTX for live processing.",
        );
        return;
      }

      const job = await createJob(
        {
          source_url: trimmed,
          language,
          note_style: noteStyle,
          output_profile: "standard",
          house_token: themeId,
        },
        { signal: controller.signal },
      );

      if (job.status === "COMPLETED") {
        router.push(`/study/${job.id}`);
        return;
      }

      if (job.status === "FAILED" || job.status === "NEEDS_USER_TRANSCRIPT") {
        applyJobOutcome(job);
        return;
      }

      router.push(`/processing/${job.id}`);
      return;
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") return;
      const mapped = err instanceof JobApiError ? err.mapped : mapJobError("NETWORK_ERROR");
      setErrorState({ error: mapped.error, hint: mapped.hint });
      setStatusMessage(null);
    } finally {
      setLoading(false);
    }
  };

  const isHinglishOrHindi = language === "hinglish" || language === "hindi";

  return (
    <section
      id="try-samjho"
      className="relative z-20 px-4 sm:px-8 lg:px-14 py-16 lg:py-24"
    >
      <div className="max-w-5xl mx-auto">
        <div className="text-center mb-8">
          <span className="font-display text-[11px] uppercase tracking-[0.26em] text-[var(--accent)]">
            Try Samjho in 3 steps
          </span>
          <h2 className="font-display text-3xl sm:text-4xl font-bold text-[var(--text-main)] mt-1">
            Turn Any Lecture Into Clear Notes
          </h2>
          <p className="font-editorial italic text-lg text-[var(--text-muted)] mt-2">
            Paste a YouTube, Wikipedia, arXiv, or public Google Doc link — or upload a PDF, DOCX, or PPTX.
          </p>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="space-y-4 max-w-3xl mx-auto" noValidate>
          <div className="input-shell rounded-2xl sm:rounded-full p-2 sm:pl-5 flex flex-col sm:flex-row sm:items-center gap-2.5">
            <div className="flex items-center gap-2.5 flex-1 min-w-0 px-2 sm:px-0">
              <Link2 className="w-4 h-4 text-[var(--accent)] shrink-0" aria-hidden="true" />
              <label htmlFor="study-input" className="sr-only">
                Paste a lecture link or topic
              </label>
              <input
                id="study-input"
                type="text"
                value={inputValue}
                onChange={(e) => {
                  setInputValue(e.target.value);
                  if (errorState) setErrorState(null);
                  if (awaitingTranscriptJob) setAwaitingTranscriptJob(null);
                }}
                placeholder="Paste a YouTube, Wikipedia, or arXiv link (or type a topic)..."
                className="flex-1 min-w-0 bg-transparent outline-none text-sm text-[var(--text-main)] placeholder:text-[var(--text-muted)]/75 py-2"
              />
            </div>

            <div className="flex items-center gap-2 justify-end">
              <input
                ref={fileInputRef}
                type="file"
                accept=".pdf,.docx,.pptx,.txt,.srt,.vtt"
                onChange={handleFileChange}
                className="sr-only"
                aria-label="Upload PDF, DOCX, PPTX, or transcript"
              />
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                className="inline-flex items-center gap-1.5 px-3.5 py-2.5 rounded-full border border-[var(--border-hair)] text-xs font-display uppercase tracking-wider text-[var(--text-main)] hover:border-[var(--accent-bright)] transition shrink-0"
              >
                <FileUp className="w-3.5 h-3.5 text-[var(--accent)]" aria-hidden="true" />
                <span>Upload</span>
              </button>

              <button
                type="submit"
                disabled={loading}
                className="px-5 sm:px-6 py-2.5 rounded-full font-display text-xs font-bold uppercase tracking-[0.12em] bg-[var(--primary-cta)] text-[var(--primary-cta-text)] hover:brightness-110 disabled:opacity-60 transition shrink-0"
              >
                {loading ? "Preparing..." : "Make notes"}
              </button>
            </div>
          </div>

          {/* Selected File Badge */}
          {selectedFile && (
            <div className="flex items-center justify-between gap-2 px-4 py-2 rounded-xl border border-[var(--border-hair)] bg-[var(--bg-surface)]/80 text-xs text-[var(--text-main)]">
              <span className="truncate">
                Attached: <strong>{selectedFile.name}</strong> (kept private in your session)
              </span>
              <button
                type="button"
                onClick={() => {
                  setSelectedFile(null);
                  if (fileInputRef.current) fileInputRef.current.value = "";
                }}
                aria-label="Remove attached file"
                className="p-1 rounded-full hover:bg-white/10"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            </div>
          )}

          {/* Step 2: Language + Note Style */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-1">
            <div className="rounded-xl border border-[var(--border-hair)] bg-[var(--bg-surface)]/75 px-4 py-2.5">
              <label
                htmlFor="language-select"
                className="block text-[10px] font-display uppercase tracking-[0.18em] text-[var(--accent)] mb-1"
              >
                Step 2 · Language
              </label>
              <select
                id="language-select"
                value={language}
                onChange={(e) => setLanguage(e.target.value as LanguageCode)}
                className="w-full bg-transparent text-sm text-[var(--text-main)] outline-none cursor-pointer"
              >
                {LANGUAGES.map((lang) => (
                  <option
                    key={lang.code}
                    value={lang.code}
                    className="bg-[#18100b] text-[#f8efe4]"
                  >
                    {lang.label} — {lang.helper}
                  </option>
                ))}
              </select>
            </div>

            <div className="rounded-xl border border-[var(--border-hair)] bg-[var(--bg-surface)]/75 px-4 py-2.5">
              <label
                htmlFor="style-select"
                className="block text-[10px] font-display uppercase tracking-[0.18em] text-[var(--accent)] mb-1"
              >
                Note style (optional)
              </label>
              <select
                id="style-select"
                value={noteStyle}
                onChange={(e) => setNoteStyle(e.target.value as NoteStyleId)}
                className="w-full bg-transparent text-sm text-[var(--text-main)] outline-none cursor-pointer"
              >
                {NOTE_STYLES.map((style) => (
                  <option
                    key={style.id}
                    value={style.id}
                    className="bg-[#18100b] text-[#f8efe4]"
                  >
                    {style.label}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <p className="text-center text-xs text-[var(--text-muted)] px-2">
            <strong className="text-[var(--accent-bright)]">{currentStyleMeta.label}:</strong>{" "}
            {currentStyleMeta.origin}
          </p>
          <p className="text-center text-[11px] text-[var(--text-muted)]/85 px-2">
            Privacy notice: Uploads are private and deletable. On the free Gemini tier, submitted
            text may be used to improve Google&apos;s models.
          </p>

          {/* Honest Error State with Retry */}
          {errorState && (
            <div
              role="alert"
              className="rounded-xl border border-[var(--status-weak)]/60 bg-[var(--status-weak)]/12 p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-sm"
            >
              <div className="flex items-start gap-2.5">
                <AlertCircle
                  className="w-4 h-4 text-[var(--status-weak)] shrink-0 mt-0.5"
                  aria-hidden="true"
                />
                <div>
                  <p className="font-semibold text-[var(--text-main)]">{errorState.error}</p>
                  {errorState.hint && (
                    <p className="text-xs text-[var(--text-muted)] mt-0.5">{errorState.hint}</p>
                  )}
                </div>
              </div>
              <button
                type="button"
                onClick={() =>
                  awaitingTranscriptJob
                    ? fileInputRef.current?.click()
                    : document.getElementById("study-input")?.focus()
                }
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full border border-[var(--border-hair)] text-xs text-[var(--text-main)] shrink-0"
              >
                <RotateCw className="w-3 h-3" aria-hidden="true" />
                {awaitingTranscriptJob ? "Upload transcript" : "Edit & retry"}
              </button>
            </div>
          )}

          {/* Status Feedback */}
          {statusMessage && !errorState && (
            <div
              role="status"
              className="rounded-xl border border-[var(--status-mastered)]/45 bg-[var(--status-mastered)]/10 px-4 py-2.5 flex items-center gap-2 text-xs text-[var(--text-main)]"
            >
              <CheckCircle2
                className="w-4 h-4 text-[var(--status-mastered)] shrink-0"
                aria-hidden="true"
              />
              <span>{statusMessage}</span>
            </div>
          )}
        </form>

        {/* Preset chips */}
        <div className="flex flex-wrap justify-center gap-2 mt-5">
          {PRESET_SAMPLES.map((sample) => (
            <button
              key={sample.id}
              type="button"
              onClick={() => applyPreset(sample)}
              className="px-3.5 py-1.5 rounded-full border border-[var(--border-hair)] text-xs text-[var(--text-muted)] hover:text-[var(--accent-bright)] hover:border-[var(--accent-bright)] transition"
            >
              ✦ {sample.label}
            </button>
          ))}
        </div>

        {/* Interactive Preview Panel */}
        <div
          className={`mt-10 rounded-2xl vellum-surface p-5 sm:p-8 shadow-2xl border border-black/15 transition-opacity ${
            loading ? "opacity-50" : "opacity-100"
          }`}
        >
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-black/15 pb-4">
            <div>
              <span className="font-display text-[10px] uppercase tracking-[0.2em] text-[var(--ink-soft)] font-bold">
                {liveResult?.result ? "Verified Study Notes" : "Sample Output Preview"} ·{" "}
                {currentStyleMeta.label} · {language.toUpperCase()}
              </span>
              <h3 className="font-display text-2xl font-bold text-[var(--ink)] mt-0.5 break-words">
                {previewLabel}
              </h3>
            </div>

            <div role="tablist" aria-label="Study output tabs" className="flex flex-wrap gap-1.5">
              {TABS.map((tab) => {
                const isActive = activeTab === tab.id;
                return (
                  <button
                    key={tab.id}
                    type="button"
                    role="tab"
                    aria-selected={isActive}
                    onClick={() => onTabChange(tab.id)}
                    className={`px-3 py-1.5 rounded-full text-[11px] font-display font-bold transition ${
                      isActive
                        ? "bg-[var(--ink)] text-[var(--vellum)]"
                        : "border border-black/25 text-[var(--ink)] hover:bg-black/10"
                    }`}
                  >
                    {tab.label}
                  </button>
                );
              })}
            </div>
          </div>

          <div role="tabpanel" className="pt-5 text-[var(--ink)]">
            {activeTab === "research" && (
              <div className="grid md:grid-cols-3 gap-5">
                <div className="md:col-span-2 space-y-2.5">
                  <h4 className="font-display font-bold text-xs uppercase tracking-wider text-[var(--ink-soft)]">
                    Core Summary
                  </h4>
                  <p className="font-body text-sm leading-relaxed">
                    {liveResult?.result
                      ? liveResult.result.summary
                      : isHinglishOrHindi
                        ? activeSample.summaryHinglish
                        : activeSample.summaryEnglish}
                  </p>
                  <p className="font-editorial italic text-base text-[var(--ink-soft)]">
                    “Phase 2+ grounds every claim with clickable page numbers, timestamps, and a
                    Samajh nahi aaya button.”
                  </p>
                </div>
                <div className="p-4 rounded-xl bg-black/5 border border-black/10 space-y-2 text-xs">
                  <div className="font-display font-bold uppercase text-[var(--ink-soft)]">
                    Key Takeaways
                  </div>
                  {(liveResult?.result?.claims.length
                    ? liveResult.result.claims.map((c) => c.text)
                    : activeSample.keyTakeaways
                  ).map((point) => (
                    <div key={point}>• {point}</div>
                  ))}
                </div>
              </div>
            )}

            {activeTab === "revision" && (
              <ul className="space-y-2.5 font-body text-sm">
                {(liveResult?.result?.revision_points.length
                  ? liveResult.result.revision_points.map((r) => r.text)
                  : activeSample.revisionPoints
                ).map((point) => (
                  <li key={point}>• {point}</li>
                ))}
              </ul>
            )}

            {activeTab === "flowchart" && (
              <div className="flex flex-col sm:flex-row items-center justify-between gap-3 text-center text-xs py-2">
                {activeSample.flowchartSteps.map((step, idx) => (
                  <React.Fragment key={step}>
                    <div
                      className={`flex-1 w-full p-4 rounded-xl border ${
                        idx === 2
                          ? "bg-[var(--ink)] text-[var(--vellum)] border-transparent"
                          : "bg-black/5 border-black/15 text-[var(--ink)]"
                      }`}
                    >
                      <div className="font-display font-bold">
                        {idx + 1}. {step}
                      </div>
                    </div>
                    {idx < 2 && (
                      <span aria-hidden="true" className="font-bold text-[var(--ink-soft)]">
                        →
                      </span>
                    )}
                  </React.Fragment>
                ))}
              </div>
            )}

            {activeTab === "flashcards" && (
              <div className="grid sm:grid-cols-2 gap-4">
                {(liveResult?.result?.flashcards.length
                  ? liveResult.result.flashcards.map((c) => ({ q: c.question, a: c.answer }))
                  : activeSample.flashcards
                ).map((card, idx, list) => (
                  <FlipFlashcard
                    key={card.q}
                    eyebrow="Sample Card"
                    question={card.q}
                    answer={card.a}
                    counterLabel={`${idx + 1} / ${list.length}`}
                  />
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
