"use client";

import { useEffect, useState } from "react";
import { Mascot } from "@/components/Mascot";

const PHRASES = [
  "Reading the problem…",
  "Checking the method…",
  "Writing hints…",
  "Almost ready…",
];

export function CoachStatus() {
  const [i, setI] = useState(0);

  useEffect(() => {
    const id = window.setInterval(() => {
      setI((n) => (n + 1) % PHRASES.length);
    }, 1200);
    return () => window.clearInterval(id);
  }, []);

  return (
    <div className="mt-3 flex items-center gap-3 self-start">
      <Mascot size={44} pose="think" />
      <div className="rounded-full bg-white/90 px-3.5 py-1.5 text-xs font-semibold text-[var(--accent)] shadow-sm">
        {PHRASES[i]}
      </div>
    </div>
  );
}
