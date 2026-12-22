"use client";

import { useTheme } from "@/components/providers/ThemeProvider";

export function ArchDecorations() {
  const { theme } = useTheme();

  if (!theme.decorations.archFrame && !theme.decorations.lantern && !theme.decorations.silhouette) {
    return null;
  }

  return (
    <>
      {theme.decorations.archFrame && (
        <div
          aria-hidden="true"
          className="arch-frame fixed inset-0 pointer-events-none z-30 hidden md:block"
        >
          {theme.decorations.lantern && (
            <div className="absolute top-0 right-12 lg:right-20 lantern-sway">
              <div className="w-[1.5px] h-16 bg-gradient-to-b from-amber-900/80 to-amber-400/80 mx-auto" />
              <div className="relative w-7 h-10 rounded-b-xl rounded-t-md border border-amber-400/70 bg-amber-950/70 flex items-center justify-center shadow-[0_0_24px_rgba(245,190,90,0.4)]">
                <div className="w-3 h-5 rounded-full bg-gradient-to-t from-amber-500 via-amber-200 to-white shadow-[0_0_16px_#ffbe55]" />
              </div>
            </div>
          )}
        </div>
      )}

      {theme.decorations.silhouette && (
        <svg
          aria-hidden="true"
          className="fixed bottom-0 left-1/2 -translate-x-1/2 w-[125%] max-w-[1600px] h-auto opacity-25 pointer-events-none z-0 transition-opacity duration-700"
          viewBox="0 0 1440 340"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
        >
          <path
            d="M0 340V270L90 250L160 265L250 220L320 238L390 190L420 190L435 120L450 190L475 190L490 140L510 195L560 205L590 110L605 55L620 110L645 140L670 95L685 38L700 95L720 130L755 150L785 88L800 50L815 88L845 160L890 155L915 110L935 165L990 198L1070 218L1140 195L1240 245L1350 235L1440 275V340H0Z"
            fill="var(--bg-surface)"
          />
          <rect x="602" y="135" width="6" height="10" rx="3" fill="var(--accent-bright)" opacity="0.8" />
          <rect x="682" y="115" width="6" height="11" rx="3" fill="var(--accent-bright)" opacity="0.85" />
          <rect x="796" y="128" width="5" height="9" rx="2" fill="var(--accent-bright)" opacity="0.7" />
        </svg>
      )}
    </>
  );
}
