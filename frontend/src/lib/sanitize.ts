/**
 * Lightweight XSS sanitization helpers for rendered untrusted text and Mermaid labels.
 * Primary defence is React JSX text escaping (no dangerouslySetInnerHTML on source text).
 */

export function sanitizePlainText(raw: string): string {
  return raw
    .replace(/[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]/g, "")
    .replace(/<script[\s\S]*?<\/script>/gi, "")
    .replace(/javascript:/gi, "")
    .trim();
}

export function sanitizeMermaidSource(raw: string): string {
  const cleaned = raw
    .replace(/<[^>]+>/g, "")
    .replace(/click\s+\S+\s+href\s+["'][^"']*["']/gi, "")
    .replace(/javascript:/gi, "")
    .trim();
  if (!/^(flowchart|graph|sequenceDiagram|stateDiagram)/i.test(cleaned)) {
    return "flowchart TD\n  A[\"Source\"] --> B[\"Summary\"]";
  }
  return cleaned;
}

export function formatCitationLabel(ref: {
  page_num?: number | null;
  start_sec?: number | null;
  chunk_index?: number;
}): string {
  if (typeof ref.page_num === "number") return `p.${ref.page_num}`;
  if (typeof ref.start_sec === "number") {
    const total = Math.max(0, Math.floor(ref.start_sec));
    const mm = Math.floor(total / 60);
    const ss = String(total % 60).padStart(2, "0");
    return `${mm}:${ss}`;
  }
  return `chunk #${(ref.chunk_index ?? 0) + 1}`;
}
