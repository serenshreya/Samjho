export type ParticleStyle = "steam" | "dust" | "bubbles" | "embers" | "none";

export interface ThemeColors {
  bgVoid: string;
  bgDeep: string;
  bgSurface: string;
  paper: string;
  paperDeep: string;
  ink: string;
  inkSoft: string;
  accent: string;
  accentBright: string;
  accentDim: string;
  accentGlow: string;
  primaryCta: string;
  primaryCtaText: string;
  watermark: string;
  borderHair: string;
  textMain: string;
  textMuted: string;
  seal: string;
  shadowAmbient: string;
  statusWeak: string;
  statusReview: string;
  statusMastered: string;
}

export interface ThemeFonts {
  display: string;
  editorial: string;
  body: string;
}

export interface ThemeDecorations {
  archFrame: boolean;
  lantern: boolean;
  silhouette: boolean;
  grainOpacity: number;
}

export interface ThemeTokens {
  id: string;
  name: string;
  subtitle: string;
  tagline: string;
  motto: string;
  watermark: string;
  mode: "dark" | "light";
  pack: "core" | "hogwarts-pack";
  colors: ThemeColors;
  fonts: ThemeFonts;
  particles: {
    enabled: boolean;
    style: ParticleStyle;
    colors: string[];
  };
  decorations: ThemeDecorations;
  swatches: string[];
}

export interface SortingQuestion {
  prompt: string;
  options: {
    label: string;
    themeId: string;
  }[];
}

export interface ThemePack {
  id: string;
  label: string;
  description: string;
  themes: ThemeTokens[];
  sortingQuiz?: SortingQuestion[];
}
