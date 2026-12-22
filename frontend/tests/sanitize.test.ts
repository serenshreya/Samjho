import { describe, expect, it } from "vitest";

import { formatCitationLabel, sanitizeMermaidSource, sanitizePlainText } from "@/lib/sanitize";

describe("sanitize helpers (XSS & Mermaid safety)", () => {
  it("strips script tags and javascript schemes from plain text", () => {
    expect(sanitizePlainText("Hello <script>alert(1)</script> world")).toBe("Hello  world");
    expect(sanitizePlainText("javascript:alert(1)")).toBe("alert(1)");
  });

  it("strips HTML tags and click href injection from Mermaid source", () => {
    const dirty = 'flowchart TD\n  A["<img src=x onerror=alert(1)>"] --> B[Done]\n  click A href "javascript:alert(1)"';
    const clean = sanitizeMermaidSource(dirty);
    expect(clean).not.toContain("<img");
    expect(clean).not.toContain("javascript:");
    expect(clean).toContain("flowchart TD");
  });

  it("formats page, timestamp, and chunk citations cleanly", () => {
    expect(formatCitationLabel({ page_num: 4 })).toBe("p.4");
    expect(formatCitationLabel({ start_sec: 125 })).toBe("2:05");
    expect(formatCitationLabel({ chunk_index: 2 })).toBe("chunk #3");
  });
});
