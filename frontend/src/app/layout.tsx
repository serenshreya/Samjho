import type { Metadata } from "next";
import { Cinzel, Cormorant_Garamond, Inter, Lora } from "next/font/google";

import { MusicProvider } from "@/components/layout/MusicPlayer";
import { ThemeProvider } from "@/components/providers/ThemeProvider";
import "./globals.css";

const cinzel = Cinzel({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700", "800"],
  variable: "--font-cinzel",
  display: "swap",
});

const cormorant = Cormorant_Garamond({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  style: ["normal", "italic"],
  variable: "--font-cormorant",
  display: "swap",
});

const lora = Lora({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  style: ["normal", "italic"],
  variable: "--font-lora",
  display: "swap",
});

const inter = Inter({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-inter",
  display: "swap",
});

const siteUrl = process.env.NEXT_PUBLIC_SITE_URL ?? "http://localhost:3000";

export const metadata: Metadata = {
  metadataBase: new URL(siteUrl),
  title: {
    default: "Samjho — Lecture in. Samajh out.",
    template: "%s | Samjho",
  },
  description:
    "Open-source, free, ad-free study tool that turns lectures, links, and PDFs into clear exam notes, revision sheets, flowcharts, and flashcards in Hinglish, English, and Hindi.",
  openGraph: {
    title: "Samjho — Lecture in. Samajh out.",
    description:
      "Turn lectures, links, and PDFs into easy, detailed exam notes in Hinglish, English, or Hindi. Free, open source, and no ads.",
    type: "website",
    siteName: "Samjho",
    url: siteUrl,
  },
  robots: {
    index: true,
    follow: true,
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      data-theme="espresso-crema"
      data-theme-mode="dark"
      className={`${cinzel.variable} ${cormorant.variable} ${lora.variable} ${inter.variable}`}
      suppressHydrationWarning
    >
      <body className="antialiased selection:bg-amber-400/30">
        <a
          href="#main-content"
          className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-[100] focus:px-4 focus:py-2 focus:rounded-full focus:bg-[var(--primary-cta)] focus:text-[var(--primary-cta-text)] focus:font-display focus:text-xs"
        >
          Skip to main content
        </a>
        <ThemeProvider>
          <MusicProvider>{children}</MusicProvider>
        </ThemeProvider>
      </body>
    </html>
  );
}
