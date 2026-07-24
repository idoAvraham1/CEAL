"use client";

import { useState } from "react";
import type { PracticeTwin } from "@/lib/types";

type Feedback = { kind: "correct" | "wrong" | "empty"; text: string } | null;

export function TwinWidget({ twin }: { twin: PracticeTwin }) {
  const [value, setValue] = useState("");
  const [feedback, setFeedback] = useState<Feedback>(null);

  function check() {
    const got = value.trim().toLowerCase();
    const want = String(twin.parent_answer).trim().toLowerCase();
    if (!got) {
      setFeedback({ kind: "empty", text: "Type an answer first." });
      return;
    }
    const numMatch =
      !Number.isNaN(parseFloat(got)) &&
      parseFloat(got) === parseFloat(want);
    if (got === want || numMatch) {
      setFeedback({ kind: "correct", text: `Correct! Answer: ${want}` });
    } else {
      setFeedback({
        kind: "wrong",
        text: `Not quite — try the method from the hints.`,
      });
    }
  }

  const color =
    feedback?.kind === "correct" ? "var(--color-good)" : "var(--color-warn)";

  return (
    <div className="ceal-twin">
      <div className="flex items-start justify-between gap-3">
        <div className="text-[15px]">{twin.problem_text}</div>
        {twin.difficulty && (
          <span className="shrink-0 rounded-full bg-[#f1f5f9] px-2 py-0.5 text-[11px] font-bold text-[#64748b]">
            {twin.difficulty.replace(/_/g, " ")}
          </span>
        )}
      </div>
      <div className="mt-2.5 flex gap-2">
        <input
          className="field flex-1"
          placeholder="Your answer"
          value={value}
          onChange={(e) => setValue(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && check()}
        />
        <button
          className="rounded-[11px] px-3.5 py-2 font-semibold"
          style={{ background: "var(--accent-soft)", color: "var(--accent)" }}
          onClick={check}
        >
          Check
        </button>
      </div>
      {feedback && (
        <div className="mt-2 text-sm font-semibold" style={{ color }}>
          {feedback.text}
        </div>
      )}
    </div>
  );
}
