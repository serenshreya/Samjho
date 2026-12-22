import type { ThemeTokens } from "./schema";

export function themeToCssVars(theme: ThemeTokens): Record<string, string> {
  return {
    "--bg-void": theme.colors.bgVoid,
    "--bg-deep": theme.colors.bgDeep,
    "--bg-surface": theme.colors.bgSurface,
    "--vellum": theme.colors.paper,
    "--vellum-deep": theme.colors.paperDeep,
    "--ink": theme.colors.ink,
    "--ink-soft": theme.colors.inkSoft,
    "--accent": theme.colors.accent,
    "--accent-bright": theme.colors.accentBright,
    "--accent-dim": theme.colors.accentDim,
    "--accent-glow": theme.colors.accentGlow,
    "--primary-cta": theme.colors.primaryCta,
    "--primary-cta-text": theme.colors.primaryCtaText,
    "--watermark": theme.colors.watermark,
    "--border-hair": theme.colors.borderHair,
    "--text-main": theme.colors.textMain,
    "--text-muted": theme.colors.textMuted,
    "--wax": theme.colors.seal,
    "--shadow-ambient": theme.colors.shadowAmbient,
    "--status-weak": theme.colors.statusWeak,
    "--status-review": theme.colors.statusReview,
    "--status-mastered": theme.colors.statusMastered,
    "--font-display": theme.fonts.display,
    "--font-editorial": theme.fonts.editorial,
    "--font-body": theme.fonts.body,
    "--grain-opacity": String(theme.decorations.grainOpacity),
  };
}
