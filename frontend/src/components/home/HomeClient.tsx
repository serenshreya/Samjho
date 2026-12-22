"use client";

import { useState } from "react";

import { HeroSection, type PreviewTab } from "@/components/home/HeroSection";
import { HowItWorksAndCyber } from "@/components/home/HowItWorksAndCyber";
import { StudyInputEngine } from "@/components/home/StudyInputEngine";
import { ThemeGalleryPreview } from "@/components/home/ThemeGalleryPreview";
import { ArchDecorations } from "@/components/layout/ArchDecorations";
import { FloatingNav } from "@/components/layout/FloatingNav";
import { Footer } from "@/components/layout/Footer";
import { ParticlesCanvas } from "@/components/ui/ParticlesCanvas";

export function HomeClient() {
  const [previewTab, setPreviewTab] = useState<PreviewTab>("research");

  return (
    <div className="stage-bg relative min-h-screen">
      <ParticlesCanvas />
      <div className="grain-overlay fixed inset-0 z-0" aria-hidden="true" />
      <ArchDecorations />

      <FloatingNav />

      <main id="main-content" className="relative z-10">
        <HeroSection onSelectPreviewTab={setPreviewTab} />
        <StudyInputEngine activeTab={previewTab} onTabChange={setPreviewTab} />
        <ThemeGalleryPreview />
        <HowItWorksAndCyber />
      </main>

      <Footer />
    </div>
  );
}
