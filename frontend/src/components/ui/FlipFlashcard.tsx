"use client";

import { useState } from "react";
import { RotateCcw } from "lucide-react";

interface FlipFlashcardProps {
  eyebrow: string;
  question: string;
  answer: string;
  counterLabel?: string;
  className?: string;
}

export function FlipFlashcard({
  eyebrow,
  question,
  answer,
  counterLabel = "1 / 4",
  className = "",
}: FlipFlashcardProps) {
  const [flipped, setFlipped] = useState(false);

  return (
    <button
      type="button"
      onClick={() => setFlipped((prev) => !prev)}
      aria-pressed={flipped}
      aria-label={flipped ? `Answer: ${answer}. Click to show question.` : `Flashcard: ${question}. Click to reveal answer.`}
      className={`perspective-stage group relative block w-full text-left cursor-pointer rounded-xl focus-visible:outline-2 ${flipped ? "flipped" : ""} ${className}`}
    >
      <div className="flip-inner relative w-full h-full min-h-[196px]">
        {/* Front Face */}
        <div className="flip-face absolute inset-0 rounded-xl p-5 border border-[var(--border-hair)] bg-[var(--bg-surface)]/95 flex flex-col justify-between shadow-2xl">
          <div>
            <div className="text-[10px] font-display uppercase tracking-[0.22em] text-[var(--accent)]">
              {eyebrow}
            </div>
            <h3 className="font-display text-lg font-bold text-[var(--text-main)] mt-1">
              Flashcards
            </h3>
            <div className="mt-3 p-3 rounded-lg bg-black/20 border border-[var(--border-hair)] text-sm font-editorial italic text-[var(--accent-bright)] text-center leading-snug">
              “{question}”
            </div>
          </div>
          <div className="flex items-center justify-between pt-2.5 border-t border-[var(--border-hair)] text-[11px] text-[var(--text-muted)]">
            <span>Tap or press Enter to flip</span>
            <span className="font-display text-[var(--accent)]">{counterLabel}</span>
          </div>
        </div>

        {/* Back Face */}
        <div className="flip-face flip-back absolute inset-0 vellum-surface rounded-xl p-5 border border-[var(--border-hair)] flex flex-col justify-between shadow-2xl">
          <div>
            <div className="text-[10px] font-display font-bold uppercase tracking-[0.2em] text-[var(--ink-soft)]">
              Answer
            </div>
            <p className="font-editorial text-base font-semibold text-[var(--ink)] mt-2.5 leading-snug">
              {answer}
            </p>
          </div>
          <div className="flex items-center gap-1.5 text-[11px] font-display font-semibold text-[var(--ink-soft)] pt-2 border-t border-black/15">
            <RotateCcw className="w-3.5 h-3.5" aria-hidden="true" />
            <span>Flip back to question</span>
          </div>
        </div>
      </div>
    </button>
  );
}
