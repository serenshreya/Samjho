export const ALLOWED_UPLOAD_EXTENSIONS = [".pdf", ".docx", ".pptx", ".txt", ".srt", ".vtt"];
export const MAX_UPLOAD_MB = 50;

export interface ValidationResult {
  valid: boolean;
  kind?: "youtube" | "wikipedia" | "arxiv" | "gdoc" | "web" | "topic";
  error?: string;
  hint?: string;
}

const PRIVATE_HOST_PATTERNS = [
  /^localhost$/i,
  /^127\./,
  /^10\./,
  /^192\.168\./,
  /^169\.254\./,
  /^172\.(1[6-9]|2\d|3[0-1])\./,
  /^0\.0\.0\.0$/,
  /^\[::1\]$/,
  /\.local$/i,
  /\.internal$/i,
];

export function validateStudyInput(raw: string): ValidationResult {
  const value = raw.trim();
  if (!value) {
    return {
      valid: false,
      error: "Please paste a link, pick a preset, or upload a file first.",
      hint: "Try one of the sample chips below to see how Samjho formats notes.",
    };
  }

  const looksLikeUrl =
    /^https?:\/\//i.test(value) ||
    /^(www\.)?(youtube\.com|youtu\.be|wikipedia\.org|arxiv\.org|docs\.google\.com)/i.test(value);

  if (!looksLikeUrl) {
    if (value.length < 3) {
      return {
        valid: false,
        error: "That topic looks too short.",
        hint: "Enter at least 3 characters (for example: 'OSI Model' or 'Photosynthesis').",
      };
    }
    return { valid: true, kind: "topic" };
  }

  let parsed: URL;
  try {
    parsed = new URL(/^https?:\/\//i.test(value) ? value : `https://${value}`);
  } catch {
    return {
      valid: false,
      error: "That link doesn't look valid.",
      hint: "Copy the full URL starting with https:// and try again.",
    };
  }

  if (parsed.protocol !== "https:" && parsed.protocol !== "http:") {
    return {
      valid: false,
      error: "Only http:// or https:// links are allowed.",
      hint: "Remove special link schemes and paste a standard web link.",
    };
  }

  if (PRIVATE_HOST_PATTERNS.some((pattern) => pattern.test(parsed.hostname))) {
    return {
      valid: false,
      error: "Private or local network links are blocked for security.",
      hint: "Paste a public link (YouTube, Wikipedia, arXiv, or public Google Doc) or upload a file directly.",
    };
  }

  const host = parsed.hostname.toLowerCase();
  if (host.includes("youtube.com") || host === "youtu.be") {
    return { valid: true, kind: "youtube" };
  }
  if (host.endsWith("wikipedia.org")) {
    return { valid: true, kind: "wikipedia" };
  }
  if (host.endsWith("arxiv.org")) {
    return { valid: true, kind: "arxiv" };
  }
  if (host === "docs.google.com") {
    return { valid: true, kind: "gdoc" };
  }

  return { valid: true, kind: "web" };
}

export function validateUploadFile(file: File): { valid: boolean; error?: string; hint?: string } {
  const lower = file.name.toLowerCase();
  const allowed = ALLOWED_UPLOAD_EXTENSIONS.some((ext) => lower.endsWith(ext));
  if (!allowed) {
    return {
      valid: false,
      error: `Unsupported file type: ${file.name}`,
      hint: `Upload a PDF, DOCX, PPTX, or transcript file (${ALLOWED_UPLOAD_EXTENSIONS.join(", ")}).`,
    };
  }
  if (file.size === 0) {
    return {
      valid: false,
      error: "This file appears to be empty.",
      hint: "Check the file on your device and try uploading again.",
    };
  }
  if (file.size > MAX_UPLOAD_MB * 1024 * 1024) {
    return {
      valid: false,
      error: `File exceeds the ${MAX_UPLOAD_MB} MB upload limit.`,
      hint: "Split very large PDFs into chapters or compress embedded images, then retry.",
    };
  }
  return { valid: true };
}
