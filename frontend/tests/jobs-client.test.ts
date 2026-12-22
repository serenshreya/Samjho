import { afterEach, describe, expect, it, vi } from "vitest";

import {
  clearDraft,
  createJob,
  loadDraft,
  mapJobError,
  saveDraft,
  waitForJobCompletion,
  type ApiErrorCode,
} from "@/lib/jobs-client";

describe("jobs-client transport & error hardening", () => {
  afterEach(() => {
    vi.restoreAllMocks();
    clearDraft();
  });

  it("maps every required backend error code to an explicit retryable UI message", () => {
    const required: ApiErrorCode[] = [
      "INVALID_URL",
      "SSRF_BLOCKED",
      "QUOTA_EXCEEDED",
      "TRANSCRIPT_UNAVAILABLE",
      "PROVIDER_TIMEOUT",
      "SCHEMA_VALIDATION_FAILED",
    ];
    for (const code of required) {
      const mapped = mapJobError(code);
      expect(mapped.code).toBe(code);
      expect(mapped.error.length).toBeGreaterThan(8);
      expect(mapped.hint.length).toBeGreaterThan(8);
      expect(mapped.retryable).toBe(true);
    }
  });

  it("persists and restores draft fields in sessionStorage until cleared", () => {
    saveDraft({
      url: "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
      language: "hinglish",
      noteStyle: "cornell",
      houseToken: "grand-hall",
      jobId: "job-123",
    });

    const loaded = loadDraft();
    expect(loaded).toEqual({
      url: "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
      language: "hinglish",
      noteStyle: "cornell",
      houseToken: "grand-hall",
      jobId: "job-123",
      lastEventSeq: undefined,
    });

    clearDraft();
    expect(loadDraft()).toBeNull();
  });

  it("maps non-OK API responses into typed JobApiError", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: false,
        status: 429,
        json: async () => ({
          error_code: "QUOTA_EXCEEDED",
          message: "YouTube API quota exceeded.",
          hint: "Retry later.",
        }),
      }),
    );

    await expect(
      createJob({
        source_url: "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        language: "hinglish",
        note_style: "feynman",
      }),
    ).rejects.toMatchObject({
      mapped: {
        code: "QUOTA_EXCEEDED",
        retryable: true,
      },
    });
  });

  it("returns NEEDS_USER_TRANSCRIPT cleanly without hanging when polling follows stream", async () => {
    const fetchMock = vi
      .fn()
      .mockRejectedValueOnce(new Error("SSE dropped"))
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        json: async () => ({
          id: "job-fallback",
          idempotency_key: "key-1",
          status: "NEEDS_USER_TRANSCRIPT",
          progress_pct: 25,
          stage_message: "Waiting for user transcript.",
          canonical_url: "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
          source_type: "youtube",
          output_profile: "standard",
          language: "hinglish",
          note_style: "feynman",
          prompt_version: "v1.0.0",
          attempts: 1,
          max_attempts: 3,
          dead_lettered: false,
          cache_hit: false,
          error_code: "TRANSCRIPT_UNAVAILABLE",
          retryable: true,
          last_event_seq: 3,
        }),
      });
    vi.stubGlobal("fetch", fetchMock);

    const job = await waitForJobCompletion("job-fallback", {
      lastEventSeq: 2,
      pollIntervalMs: 10,
      maxWaitMs: 1000,
    });
    expect(job.status).toBe("NEEDS_USER_TRANSCRIPT");
    expect(job.error_code).toBe("TRANSCRIPT_UNAVAILABLE");
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });
});
