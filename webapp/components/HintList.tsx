"use client";

import { useState } from "react";
import type { Hint } from "@/lib/types";

export function HintList({ hints }: { hints: Hint[] }) {
  const ordered = [...hints].sort((a, b) => a.level - b.level);
  const [shown, setShown] = useState(1);

  return (
    <div>
      {ordered.map((h, i) => (
        <div key={h.level} className={`ceal-hint ${i >= shown ? "locked" : ""}`}>
          <div className="lvl">
            Hint {h.level}
            {h.targets_mistake && (
              <span
                className="ml-2 font-semibold normal-case tracking-normal"
                style={{ color: "var(--color-warn)" }}
              >
                • based on your attempt
              </span>
            )}
          </div>
          <div className="mt-1.5 text-[15px] leading-relaxed">{h.text}</div>
        </div>
      ))}
      {shown < ordered.length && (
        <div className="mt-2.5">
          <button className="btn-accent" onClick={() => setShown((s) => s + 1)}>
            Show next hint
          </button>
        </div>
      )}
    </div>
  );
}
