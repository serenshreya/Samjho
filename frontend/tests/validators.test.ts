import { describe, expect, it } from "vitest";

import { validateStudyInput, validateUploadFile } from "@/lib/validators";

describe("validateStudyInput", () => {
  it("rejects empty input with a helpful hint", () => {
    const res = validateStudyInput("   ");
    expect(res.valid).toBe(false);
    expect(res.hint).toBeTruthy();
  });

  it("blocks localhost and private network URLs (SSRF hygiene)", () => {
    expect(validateStudyInput("http://localhost:8000/secret").valid).toBe(false);
    expect(validateStudyInput("http://127.0.0.1/admin").valid).toBe(false);
    expect(validateStudyInput("http://169.254.169.254/latest/meta-data").valid).toBe(false);
    expect(validateStudyInput("http://192.168.1.10/notes").valid).toBe(false);
  });

  it("accepts public YouTube, Wikipedia, arXiv, and Google Docs links", () => {
    expect(validateStudyInput("https://www.youtube.com/watch?v=dQw4w9WgXcQ").kind).toBe("youtube");
    expect(validateStudyInput("https://en.wikipedia.org/wiki/OSI_model").kind).toBe("wikipedia");
    expect(validateStudyInput("https://arxiv.org/abs/1706.03762").kind).toBe("arxiv");
    expect(validateStudyInput("https://docs.google.com/document/d/abc123/edit").kind).toBe("gdoc");
  });

  it("accepts plain topics", () => {
    expect(validateStudyInput("OSI Model").kind).toBe("topic");
  });
});

describe("validateUploadFile", () => {
  it("accepts PDF files under the limit", () => {
    const file = new File(["%PDF-1.4"], "lecture.pdf", { type: "application/pdf" });
    expect(validateUploadFile(file).valid).toBe(true);
  });

  it("rejects executable or unsupported extensions", () => {
    const file = new File(["echo hi"], "virus.exe", { type: "application/octet-stream" });
    expect(validateUploadFile(file).valid).toBe(false);
  });

  it("rejects empty files", () => {
    const file = new File([], "empty.pdf", { type: "application/pdf" });
    expect(validateUploadFile(file).valid).toBe(false);
  });
});
