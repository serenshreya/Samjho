export type JobStatus =
  | "QUEUED"
  | "VALIDATING"
  | "EXTRACTING"
  | "CHUNKING"
  | "EMBEDDING"
  | "GENERATING"
  | "VERIFYING"
  | "COMPLETED"
  | "FAILED"
  | "NEEDS_USER_TRANSCRIPT";

export type ApiErrorCode =
  | "INVALID_URL"
  | "SSRF_BLOCKED"
  | "QUOTA_EXCEEDED"
  | "TRANSCRIPT_UNAVAILABLE"
  | "PROVIDER_TIMEOUT"
  | "SCHEMA_VALIDATION_FAILED"
  | "INVALID_FILE_TYPE"
  | "FILE_TOO_LARGE"
  | "JOB_TIMEOUT"
  | "NETWORK_ERROR";

export interface MappedJobError {
  code: ApiErrorCode;
  error: string;
  hint: string;
  retryable: boolean;
}

export interface JobDraft {
  url: string;
  language: string;
  noteStyle: string;
  houseToken: string;
  jobId?: string;
  lastEventSeq?: number;
}

export interface JobEventPayload {
  seq: number;
  status: JobStatus;
  progress_pct: number;
  message: string;
  error_code?: string | null;
}

export interface VerifiedStudyClaim {
  text: string;
  citations: {
    chunk_id: string;
    chunk_index: number;
    start_sec?: number | null;
    end_sec?: number | null;
    page_num?: number | null;
    quote?: string;
  }[];
}

export interface VerifiedStudyResult {
  source_id: string;
  title: string;
  summary: string;
  claims: VerifiedStudyClaim[];
  revision_points: VerifiedStudyClaim[];
  flowchart_mermaid: string;
  flashcards: { question: string; answer: string }[];
  questions: { marks: number; prompt: string; answer: string }[];
  unverified_claims: string[];
  verification_passed_count: number;
  verification_flagged_count: number;
}

export interface JobResponseDTO {
  id: string;
  idempotency_key: string;
  status: JobStatus;
  progress_pct: number;
  stage_message: string;
  source_id?: string | null;
  canonical_url: string;
  source_type: string;
  output_profile: string;
  language: string;
  note_style: string;
  prompt_version: string;
  attempts: number;
  max_attempts: number;
  dead_lettered: boolean;
  cache_hit: boolean;
  error_code?: string | null;
  error_message?: string | null;
  error_hint?: string | null;
  retryable: boolean;
  result?: VerifiedStudyResult | null;
  last_event_seq: number;
}

export const DRAFT_STORAGE_KEY = "samjho.jobDraft";
const API_BASE = (process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8001").replace(/\/$/, "");

export const ERROR_CODE_COPY: Record<ApiErrorCode, Omit<MappedJobError, "code">> = {
  INVALID_URL: {
    error: "That link is invalid or unsupported.",
    hint: "Paste a full https:// link (single YouTube video, Wikipedia, arXiv, or public Google Doc).",
    retryable: true,
  },
  SSRF_BLOCKED: {
    error: "Private or local network links are blocked for security.",
    hint: "Paste a publicly accessible web URL or upload a file directly.",
    retryable: true,
  },
  QUOTA_EXCEEDED: {
    error: "API quota or rate limit reached right now.",
    hint: "Wait a moment and retry — your URL, language, and note style are safely saved.",
    retryable: true,
  },
  TRANSCRIPT_UNAVAILABLE: {
    error: "Automated captions are unavailable for this video.",
    hint: "Paste the transcript text or upload a .txt / .srt / .vtt file below to continue without losing your link.",
    retryable: true,
  },
  PROVIDER_TIMEOUT: {
    error: "The upstream service timed out.",
    hint: "Retry in a few seconds — your draft is preserved.",
    retryable: true,
  },
  SCHEMA_VALIDATION_FAILED: {
    error: "The AI response did not pass strict verification checks.",
    hint: "Retry generation so unverified or malformed output is never shown as notes.",
    retryable: true,
  },
  INVALID_FILE_TYPE: {
    error: "That file type is not supported.",
    hint: "Upload a valid PDF, DOCX, PPTX, TXT, SRT, or VTT file.",
    retryable: false,
  },
  FILE_TOO_LARGE: {
    error: "File exceeds the maximum upload size.",
    hint: "Split large documents into chapters and upload again.",
    retryable: true,
  },
  JOB_TIMEOUT: {
    error: "Processing took too long and timed out.",
    hint: "Retry or provide a shorter transcript section.",
    retryable: true,
  },
  NETWORK_ERROR: {
    error: "Could not reach the Samjho API server.",
    hint: "Check your connection or confirm the backend is running, then retry.",
    retryable: true,
  },
};

export function mapJobError(
  rawCode: string | null | undefined,
  fallbackMessage?: string | null,
  fallbackHint?: string | null,
): MappedJobError {
  const code =
    rawCode && rawCode in ERROR_CODE_COPY ? (rawCode as ApiErrorCode) : "NETWORK_ERROR";
  const base = ERROR_CODE_COPY[code];
  return {
    code,
    error: fallbackMessage?.trim() || base.error,
    hint: fallbackHint?.trim() || base.hint,
    retryable: base.retryable,
  };
}

export function saveDraft(draft: JobDraft): void {
  try {
    sessionStorage.setItem(DRAFT_STORAGE_KEY, JSON.stringify(draft));
  } catch {
    // Ignore private-mode storage failures
  }
}

export function loadDraft(): JobDraft | null {
  try {
    const raw = sessionStorage.getItem(DRAFT_STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as Partial<JobDraft>;
    if (typeof parsed.url !== "string") return null;
    return {
      url: parsed.url,
      language: typeof parsed.language === "string" ? parsed.language : "hinglish",
      noteStyle: typeof parsed.noteStyle === "string" ? parsed.noteStyle : "feynman",
      houseToken: typeof parsed.houseToken === "string" ? parsed.houseToken : "espresso-crema",
      jobId: typeof parsed.jobId === "string" ? parsed.jobId : undefined,
      lastEventSeq: typeof parsed.lastEventSeq === "number" ? parsed.lastEventSeq : undefined,
    };
  } catch {
    return null;
  }
}

export function clearDraft(): void {
  try {
    sessionStorage.removeItem(DRAFT_STORAGE_KEY);
  } catch {
    // Ignore storage failures
  }
}

async function computeRequestTimeout<T>(
  promise: Promise<T>,
  controller: AbortController,
  timeoutMs: number,
): Promise<T> {
  const timer = window.setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await promise;
  } finally {
    window.clearTimeout(timer);
  }
}

export class JobApiError extends Error {
  public readonly mapped: MappedJobError;
  constructor(mapped: MappedJobError) {
    super(mapped.error);
    this.mapped = mapped;
  }
}

export async function createJob(
  payload: {
    source_url: string;
    language: string;
    note_style: string;
    output_profile?: string;
    house_token?: string;
  },
  options: { signal?: AbortSignal; timeoutMs?: number } = {},
): Promise<JobResponseDTO> {
  const controller = new AbortController();
  const forwardAbort = () => controller.abort();
  options.signal?.addEventListener("abort", forwardAbort, { once: true });

  try {
    const response = await computeRequestTimeout(
      fetch(`${API_BASE}/api/v1/jobs`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          source_url: payload.source_url,
          language: payload.language,
          note_style: payload.note_style,
          output_profile: payload.output_profile ?? "standard",
          house_token: payload.house_token,
        }),
        signal: controller.signal,
      }),
      controller,
      options.timeoutMs ?? 15000,
    );

    const data = (await response.json().catch(() => ({}))) as Partial<
      JobResponseDTO & { message?: string; hint?: string }
    >;

    if (!response.ok) {
      throw new JobApiError(mapJobError(data.error_code, data.message, data.hint));
    }
    return data as JobResponseDTO;
  } catch (err) {
    if (err instanceof JobApiError) throw err;
    if (err instanceof DOMException && err.name === "AbortError") {
      if (options.signal?.aborted) {
        throw err;
      }
      throw new JobApiError(mapJobError("PROVIDER_TIMEOUT"));
    }
    throw new JobApiError(mapJobError("NETWORK_ERROR"));
  } finally {
    options.signal?.removeEventListener("abort", forwardAbort);
  }
}

export async function getJob(
  jobId: string,
  options: { signal?: AbortSignal; timeoutMs?: number } = {},
): Promise<JobResponseDTO> {
  const controller = new AbortController();
  const forwardAbort = () => controller.abort();
  options.signal?.addEventListener("abort", forwardAbort, { once: true });

  try {
    const response = await computeRequestTimeout(
      fetch(`${API_BASE}/api/v1/jobs/${encodeURIComponent(jobId)}`, {
        method: "GET",
        credentials: "include",
        signal: controller.signal,
      }),
      controller,
      options.timeoutMs ?? 10000,
    );
    const data = (await response.json().catch(() => ({}))) as Partial<
      JobResponseDTO & { message?: string; hint?: string }
    >;
    if (!response.ok) {
      throw new JobApiError(mapJobError(data.error_code, data.message, data.hint));
    }
    return data as JobResponseDTO;
  } catch (err) {
    if (err instanceof JobApiError) throw err;
    if (err instanceof DOMException && err.name === "AbortError") {
      if (options.signal?.aborted) throw err;
      throw new JobApiError(mapJobError("PROVIDER_TIMEOUT"));
    }
    throw new JobApiError(mapJobError("NETWORK_ERROR"));
  } finally {
    options.signal?.removeEventListener("abort", forwardAbort);
  }
}

export async function submitTranscriptFallback(
  jobId: string,
  payload: { transcriptText?: string; file?: File; format?: "txt" | "srt" | "vtt" },
  options: { signal?: AbortSignal; timeoutMs?: number } = {},
): Promise<JobResponseDTO> {
  const controller = new AbortController();
  const forwardAbort = () => controller.abort();
  options.signal?.addEventListener("abort", forwardAbort, { once: true });

  try {
    const init: RequestInit = payload.file
      ? {
          method: "POST",
          body: (() => {
            const form = new FormData();
            form.append("file", payload.file!);
            return form;
          })(),
          signal: controller.signal,
        }
      : {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            transcript_text: payload.transcriptText ?? "",
            format: payload.format ?? "txt",
          }),
          signal: controller.signal,
        };

    const response = await computeRequestTimeout(
      fetch(`${API_BASE}/api/v1/jobs/${encodeURIComponent(jobId)}/transcript`, {
        ...init,
        credentials: "include",
      }),
      controller,
      options.timeoutMs ?? 20000,
    );
    const data = (await response.json().catch(() => ({}))) as Partial<
      JobResponseDTO & { message?: string; hint?: string }
    >;
    if (!response.ok) {
      throw new JobApiError(mapJobError(data.error_code, data.message, data.hint));
    }
    return data as JobResponseDTO;
  } catch (err) {
    if (err instanceof JobApiError) throw err;
    if (err instanceof DOMException && err.name === "AbortError") {
      if (options.signal?.aborted) throw err;
      throw new JobApiError(mapJobError("PROVIDER_TIMEOUT"));
    }
    throw new JobApiError(mapJobError("NETWORK_ERROR"));
  } finally {
    options.signal?.removeEventListener("abort", forwardAbort);
  }
}

export async function waitForJobCompletion(
  jobId: string,
  options: {
    signal?: AbortSignal;
    lastEventSeq?: number;
    maxWaitMs?: number;
    pollIntervalMs?: number;
    onProgress?: (event: JobEventPayload) => void;
  } = {},
): Promise<JobResponseDTO> {
  const maxWaitMs = options.maxWaitMs ?? 120000;
  const pollIntervalMs = options.pollIntervalMs ?? 600;
  const startedAt = Date.now();
  let cursor = options.lastEventSeq ?? 0;

  while (Date.now() - startedAt < maxWaitMs) {
    if (options.signal?.aborted) {
      throw new DOMException("Aborted", "AbortError");
    }

    // Attempt SSE stream with Last-Event-ID reconnect; fall back to polling cleanly.
    try {
      const streamResp = await fetch(
        `${API_BASE}/api/v1/jobs/${encodeURIComponent(jobId)}/stream?after_seq=${cursor}`,
        {
          headers: {
            Accept: "text/event-stream",
            ...(cursor > 0 ? { "Last-Event-ID": String(cursor) } : {}),
          },
          signal: options.signal,
        },
      );

      if (streamResp.ok && streamResp.body) {
        const reader = streamResp.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";

        while (true) {
          const { value, done } = await reader.read();
          if (done) break;
          buffer += decoder.decode(value, { stream: true });
          const frames = buffer.split("\n\n");
          buffer = frames.pop() ?? "";
          for (const frame of frames) {
            const dataLine = frame
              .split("\n")
              .find((line) => line.startsWith("data: "));
            if (!dataLine) continue;
            try {
              const ev = JSON.parse(dataLine.slice(6)) as JobEventPayload;
              if (ev.seq > cursor) {
                cursor = ev.seq;
                options.onProgress?.(ev);
              }
            } catch {
              // Skip malformed keep-alive frame
            }
          }
        }
      }
    } catch (err) {
      if (options.signal?.aborted) throw err;
      // Fall through to deterministic polling below
    }

    const latest = await getJob(jobId, { signal: options.signal });
    cursor = Math.max(cursor, latest.last_event_seq);
    if (
      latest.status === "COMPLETED" ||
      latest.status === "FAILED" ||
      latest.status === "NEEDS_USER_TRANSCRIPT"
    ) {
      return latest;
    }

    await new Promise((resolve) => window.setTimeout(resolve, pollIntervalMs));
  }

  throw new JobApiError(mapJobError("JOB_TIMEOUT"));
}

export interface StudySetChunk {
  id: string;
  chunk_index: number;
  text: string;
  page_num?: number | null;
  start_sec?: number | null;
  end_sec?: number | null;
}

export interface StudySetPayload {
  job: JobResponseDTO;
  source: {
    id: string;
    title: string;
    source_type: string;
    canonical_url: string;
    author?: string | null;
    license: string;
    attribution: string;
    quality_score: number;
    fetched_at: string;
  } | null;
  chunks: StudySetChunk[];
}

export async function uploadDocumentSource(
  file: File,
  params: { language: string; noteStyle: string; outputProfile?: string },
  options: { signal?: AbortSignal; timeoutMs?: number } = {},
): Promise<JobResponseDTO> {
  const controller = new AbortController();
  const forwardAbort = () => controller.abort();
  options.signal?.addEventListener("abort", forwardAbort, { once: true });

  const form = new FormData();
  form.append("file", file);
  form.append("language", params.language);
  form.append("note_style", params.noteStyle);
  form.append("output_profile", params.outputProfile ?? "standard");

  try {
    const response = await computeRequestTimeout(
      fetch(`${API_BASE}/api/v1/sources/upload`, {
        method: "POST",
        credentials: "include",
        body: form,
        signal: controller.signal,
      }),
      controller,
      options.timeoutMs ?? 30000,
    );
    const data = (await response.json().catch(() => ({}))) as Partial<
      JobResponseDTO & { message?: string; hint?: string }
    >;
    if (!response.ok) {
      throw new JobApiError(mapJobError(data.error_code, data.message, data.hint));
    }
    return data as JobResponseDTO;
  } catch (err) {
    if (err instanceof JobApiError) throw err;
    if (err instanceof DOMException && err.name === "AbortError") {
      if (options.signal?.aborted) throw err;
      throw new JobApiError(mapJobError("PROVIDER_TIMEOUT"));
    }
    throw new JobApiError(mapJobError("NETWORK_ERROR"));
  } finally {
    options.signal?.removeEventListener("abort", forwardAbort);
  }
}

export async function retryJob(jobId: string): Promise<JobResponseDTO> {
  const response = await fetch(`${API_BASE}/api/v1/jobs/${encodeURIComponent(jobId)}/retry`, {
    method: "POST",
    credentials: "include",
  });
  const data = (await response.json().catch(() => ({}))) as Partial<
    JobResponseDTO & { message?: string; hint?: string }
  >;
  if (!response.ok) {
    throw new JobApiError(mapJobError(data.error_code, data.message, data.hint));
  }
  return data as JobResponseDTO;
}

export async function getStudySet(jobId: string): Promise<StudySetPayload> {
  const response = await fetch(`${API_BASE}/api/v1/study-sets/${encodeURIComponent(jobId)}`, {
    method: "GET",
    credentials: "include",
  });
  if (!response.ok) {
    throw new JobApiError(mapJobError("NETWORK_ERROR", "Could not load study workspace."));
  }
  return (await response.json()) as StudySetPayload;
}

export async function simplifyText(
  jobId: string,
  text: string,
  language: string,
): Promise<string> {
  const response = await fetch(
    `${API_BASE}/api/v1/study-sets/${encodeURIComponent(jobId)}/simplify`,
    {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, language }),
    },
  );
  const data = (await response.json().catch(() => ({}))) as {
    simplified?: string;
    error_code?: string;
    message?: string;
    hint?: string;
  };
  if (!response.ok || !data.simplified) {
    throw new JobApiError(mapJobError(data.error_code, data.message, data.hint));
  }
  return data.simplified;
}

export async function exportStudySet(
  jobId: string,
  format: "pdf" | "docx",
): Promise<Blob> {
  const response = await fetch(
    `${API_BASE}/api/v1/study-sets/${encodeURIComponent(jobId)}/export`,
    {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ format }),
    },
  );
  if (!response.ok) {
    throw new JobApiError(mapJobError("NETWORK_ERROR", `Failed to export ${format.toUpperCase()}.`));
  }
  return response.blob();
}

export async function deleteSource(sourceId: string): Promise<void> {
  const response = await fetch(`${API_BASE}/api/v1/sources/${encodeURIComponent(sourceId)}`, {
    method: "DELETE",
    credentials: "include",
  });
  if (!response.ok) {
    throw new JobApiError(mapJobError("NETWORK_ERROR", "Could not delete source."));
  }
}
