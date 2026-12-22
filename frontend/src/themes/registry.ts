import { chatStyleTheme } from "./core/chat-style";
import { espressoCremaTheme } from "./core/espresso-crema";
import { latteTheme } from "./core/latte";
import { hogwartsThemePack } from "./packs/hogwarts-pack";
import type { ThemePack, ThemeTokens } from "./schema";

export const DEFAULT_THEME_ID = "espresso-crema";

export const coreThemes: ThemeTokens[] = [
  espressoCremaTheme,
  latteTheme,
  chatStyleTheme,
];

const optionalPackEnabled =
  process.env.NEXT_PUBLIC_ENABLE_HOGWARTS_PACK !== "false";

export const optionalPacks: ThemePack[] = optionalPackEnabled
  ? [hogwartsThemePack]
  : [];

export const allThemes: ThemeTokens[] = [
  ...coreThemes,
  ...optionalPacks.flatMap((pack) => pack.themes),
];

export function getThemeById(id: string | null | undefined): ThemeTokens {
  return allThemes.find((theme) => theme.id === id) ?? espressoCremaTheme;
}

export function getSortingQuiz() {
  return optionalPacks.find((pack) => pack.sortingQuiz)?.sortingQuiz ?? null;
}
