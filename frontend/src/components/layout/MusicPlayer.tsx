"use client";

import React, { createContext, useContext, useEffect, useRef, useState } from "react";
import { Volume2, VolumeX } from "lucide-react";

interface MusicContextValue {
  playing: boolean;
  toggle: () => void;
  missingTrack: boolean;
}

const MusicContext = createContext<MusicContextValue | null>(null);

export function MusicProvider({ children }: { children: React.ReactNode }) {
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const [playing, setPlaying] = useState(false);
  const [missingTrack, setMissingTrack] = useState(false);

  useEffect(() => {
    // Strictly OFF by default; never autoplay.
    const audio = new Audio("/audio/theme.mp3");
    audio.loop = true;
    audio.volume = 0.28;
    audio.preload = "none";
    const onError = () => {
      setMissingTrack(true);
      setPlaying(false);
    };
    audio.addEventListener("error", onError);
    audioRef.current = audio;

    return () => {
      audio.removeEventListener("error", onError);
      audio.pause();
      audioRef.current = null;
    };
  }, []);

  const toggle = () => {
    const audio = audioRef.current;
    if (!audio) return;
    if (playing) {
      audio.pause();
      setPlaying(false);
      return;
    }
    setMissingTrack(false);
    void audio
      .play()
      .then(() => setPlaying(true))
      .catch(() => {
        setMissingTrack(true);
        setPlaying(false);
      });
  };

  return (
    <MusicContext.Provider value={{ playing, toggle, missingTrack }}>
      {children}
      <button
        type="button"
        onClick={toggle}
        aria-pressed={playing}
        aria-label={playing ? "Pause ambient music" : "Play ambient music"}
        title={
          missingTrack
            ? "Add a licensed track at frontend/public/audio/theme.mp3 (see docs/credits.md)"
            : playing
              ? "Pause ambient music"
              : "Play ambient music (off by default)"
        }
        className="fixed bottom-5 right-5 z-50 inline-flex items-center gap-2 px-4 py-2 rounded-full border border-[var(--border-hair)] bg-[var(--bg-deep)]/90 text-[var(--text-main)] backdrop-blur-xl shadow-xl font-display text-[11px] uppercase tracking-[0.14em] hover:border-[var(--accent-bright)] transition"
      >
        {playing ? (
          <Volume2 className="w-3.5 h-3.5 text-[var(--accent-bright)]" aria-hidden="true" />
        ) : (
          <VolumeX className="w-3.5 h-3.5 text-[var(--text-muted)]" aria-hidden="true" />
        )}
        <span>{playing ? "Music On" : "Music"}</span>
      </button>
    </MusicContext.Provider>
  );
}

export function useMusic(): MusicContextValue {
  const ctx = useContext(MusicContext);
  if (!ctx) {
    throw new Error("useMusic must be used inside MusicProvider");
  }
  return ctx;
}
