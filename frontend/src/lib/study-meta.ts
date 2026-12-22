export type LanguageCode = "hinglish" | "english" | "hindi" | "tamil" | "bengali" | "marathi";

export interface LanguageOption {
  code: LanguageCode;
  label: string;
  helper: string;
}

export const LANGUAGES: LanguageOption[] = [
  { code: "hinglish", label: "Hinglish", helper: "Default · Everyday mix" },
  { code: "english", label: "English", helper: "Clear exam English" },
  { code: "hindi", label: "हिन्दी (Hindi)", helper: "Devanagari script" },
  { code: "tamil", label: "தமிழ் (Tamil)", helper: "Tamil script" },
  { code: "bengali", label: "বাংলা (Bengali)", helper: "Bengali script" },
  { code: "marathi", label: "मराठी (Marathi)", helper: "Devanagari script" },
];

export type NoteStyleId =
  | "feynman"
  | "cornell"
  | "active-recall"
  | "spaced-repetition"
  | "kaizen"
  | "indian-revision";

export interface NoteStyleOption {
  id: NoteStyleId;
  label: string;
  origin: string;
  summary: string;
}

export const NOTE_STYLES: NoteStyleOption[] = [
  {
    id: "feynman",
    label: "Feynman",
    origin: "Inspired by physicist Richard Feynman's plain-language explanation habit.",
    summary: "Simple words first, spot gaps immediately, rewrite until clear.",
  },
  {
    id: "cornell",
    label: "Cornell",
    origin: "Created by Prof. Walter Pauk at Cornell University (1940s–50s).",
    summary: "Cue questions, structured notes, and a tight bottom summary.",
  },
  {
    id: "active-recall",
    label: "Active Recall",
    origin: "Rooted in testing-effect research (Abbott 1909, Gates 1917, Roediger & Karpicke 2006).",
    summary: "Turns sections into self-test prompts instead of passive re-reading.",
  },
  {
    id: "spaced-repetition",
    label: "Spaced Repetition",
    origin: "Builds on Ebbinghaus's forgetting curve (1885), Leitner boxes (1972), and SM-2 (1987).",
    summary: "Pairs flashcards with review intervals before you forget.",
  },
  {
    id: "kaizen",
    label: "Kaizen Steps",
    origin: "Inspired by the Japanese concept Kaizen (continuous small improvement, popularized by Masaaki Imai, 1986).",
    summary: "Breaks heavy chapters into calm 10-minute micro-steps.",
  },
  {
    id: "indian-revision",
    label: "Indian Revision",
    origin: "Informed by traditional oral recitation (swadhyaya / shruti–smriti), Q&A commentary, and teaching aloud.",
    summary: "Rhythmic summary points, key-term recall chains, and viva-style aloud checks.",
  },
];

export interface PresetSample {
  id: string;
  label: string;
  sourceHint: string;
  url: string;
  summaryHinglish: string;
  summaryEnglish: string;
  keyTakeaways: string[];
  revisionPoints: string[];
  flowchartSteps: [string, string, string];
  flashcards: { q: string; a: string }[];
}

export const PRESET_SAMPLES: PresetSample[] = [
  {
    id: "osi-model",
    label: "OSI Model",
    sourceHint: "Wikipedia · Networking",
    url: "https://en.wikipedia.org/wiki/OSI_model",
    summaryHinglish:
      "OSI model network communication ko 7 clear layers mein divide karta hai — Physical (bits) se leke Application (browser/API) tak. Har layer apna specific kaam karti hai aur debug karna easy ho jaata hai.",
    summaryEnglish:
      "The OSI model splits network communication into 7 conceptual layers from Physical (raw bits) to Application (HTTP, APIs), making design and troubleshooting modular.",
    keyTakeaways: [
      "L1–L3 move bits, frames, and packets across hardware and networks.",
      "L4 manages reliable delivery, ports, and connection limits (TCP/UDP).",
      "L5–L7 handle sessions, TLS encryption, encoding, and app security.",
    ],
    revisionPoints: [
      "Mnemonic (bottom-up): Please Do Not Throw Sausage Pizza Away.",
      "Exam trap: TLS sits across L5/L6 concepts even though real stacks use TCP/IP.",
      "2-minute check: Match HTTPS, TCP, IP, and Ethernet to their layer.",
    ],
    flowchartSteps: ["Application (HTTP/TLS)", "Transport (TCP/Ports)", "Network & Bits (IP/MAC)"],
    flashcards: [
      {
        q: "Which OSI layer checks SSRF, XSS, and prompt injection?",
        a: "Layer 7 (Application) — where user input and API logic are interpreted.",
      },
      {
        q: "Why split networking into layers instead of one block?",
        a: "So you can swap, secure, or debug one layer without breaking the others.",
      },
    ],
  },
  {
    id: "quantum-mechanics",
    label: "Quantum Mechanics",
    sourceHint: "Wikipedia · Physics",
    url: "https://en.wikipedia.org/wiki/Quantum_mechanics",
    summaryHinglish:
      "Quantum mechanics bahut chhote particles (electrons, photons) ka behaviour explain karta hai. Classical physics jahan exact position batata hai, quantum mechanics probability wave use karta hai.",
    summaryEnglish:
      "Quantum mechanics describes nature at atomic and subatomic scales, replacing deterministic trajectories with wavefunctions and probability distributions.",
    keyTakeaways: [
      "Energy comes in discrete packets (quanta), not just smooth streams.",
      "Wave-particle duality explains interference and photoelectric effects.",
      "Measurement collapses probabilities into a specific observed outcome.",
    ],
    revisionPoints: [
      "One-line rule: Think probabilities first, classical certainty second.",
      "Exam trap: Uncertainty isn't faulty instruments — it's a built-in limit.",
      "Memory hook: Photon packets knock electrons loose like tiny billiard balls.",
    ],
    flowchartSteps: ["Wavefunction (ψ)", "Superposition & Rules", "Measured Outcome"],
    flashcards: [
      {
        q: "What does |ψ(x)|² represent in plain words?",
        a: "The probability density of finding a particle at position x.",
      },
      {
        q: "Why do exams often test the photoelectric effect?",
        a: "It shows light transfers energy in discrete quanta (photons).",
      },
    ],
  },
  {
    id: "organic-chemistry",
    label: "Organic Chemistry",
    sourceHint: "Wikipedia · Chemistry",
    url: "https://en.wikipedia.org/wiki/Organic_chemistry",
    summaryHinglish:
      "Organic chemistry mein carbon compounds aur unke reactions padhte hain. Mechanisms ratne ke bajaye electron flow (nucleophile → electrophile) samjho — aadha syllabus khud solve ho jaayega.",
    summaryEnglish:
      "Organic chemistry studies carbon-based molecules. Tracking electron flow from electron-rich nucleophiles to electron-poor electrophiles predicts most reaction mechanisms.",
    keyTakeaways: [
      "Functional groups drive reactivity far more than carbon chain length.",
      "Curved arrows always trace electron-pair movement, never atoms.",
      "Resonance and inductive effects decide intermediate stability.",
    ],
    revisionPoints: [
      "One-line rule: Follow the electrons, not memorized arrows.",
      "Exam trap: Confusing thermodynamic (stable) vs kinetic (fast) products.",
      "Memory hook: Nucleophile loves positive charge; electrophile seeks electrons.",
    ],
    flowchartSteps: ["Functional Group", "Electron Flow Arrow", "Stable Product"],
    flashcards: [
      {
        q: "Which direction do curved reaction arrows always point?",
        a: "From an electron source (lone pair or bond) toward an electron sink.",
      },
      {
        q: "Why does resonance stabilize a carbocation or carbanion?",
        a: "It spreads charge across multiple atoms instead of trapping it on one.",
      },
    ],
  },
];
