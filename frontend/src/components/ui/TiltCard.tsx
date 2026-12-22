"use client";

import React, { useState } from "react";
import { useTheme } from "@/components/providers/ThemeProvider";

interface TiltCardProps {
  children: React.ReactNode;
  className?: string;
}

export function TiltCard({ children, className = "" }: TiltCardProps) {
  const { effectsEnabled } = useTheme();
  const [transform, setTransform] = useState<string>("");

  const handleMouseMove = (event: React.MouseEvent<HTMLDivElement>) => {
    if (!effectsEnabled) return;
    const rect = event.currentTarget.getBoundingClientRect();
    const x = (event.clientX - rect.left) / rect.width - 0.5;
    const y = (event.clientY - rect.top) / rect.height - 0.5;
    setTransform(
      `perspective(900px) rotateY(${(x * 11).toFixed(2)}deg) rotateX(${(-y * 11).toFixed(2)}deg) scale(1.02)`,
    );
  };

  const handleMouseLeave = () => {
    setTransform("");
  };

  return (
    <div
      className={`transition-transform duration-300 ease-out ${className}`}
      style={effectsEnabled && transform ? { transform } : undefined}
      onMouseMove={handleMouseMove}
      onMouseLeave={handleMouseLeave}
    >
      {children}
    </div>
  );
}
