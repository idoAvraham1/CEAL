"use client";

import type { SessionResponse } from "@/lib/types";
import { SolutionUnlock } from "@/components/SolutionUnlock";
import { MathText } from "@/components/MathText";

/** Main-exercise parent gate — answer, steps, concept, teaching notes. */
export function ParentGate({ session }: { session: SessionResponse }) {
  return (
    <SolutionUnlock
      answer={session.parent_answer}
      solutionSteps={session.solution_steps}
      extras={
        <>
          {session.concept_summary ? (
            <>
              <h3 className="mt-3 mb-1.5 text-xs font-bold uppercase tracking-wide text-[var(--color-muted)]">
                Why this matters
              </h3>
              <p className="text-sm text-[var(--color-ink)]/80">
                <MathText text={session.concept_summary} />
              </p>
            </>
          ) : null}
          {session.teaching_notes ? (
            <>
              <h3 className="mt-3 mb-1.5 text-xs font-bold uppercase tracking-wide text-[var(--color-muted)]">
                Teaching note
              </h3>
              <p className="text-sm text-[var(--color-ink)]/80">
                <MathText text={session.teaching_notes} />
              </p>
            </>
          ) : null}
        </>
      }
    />
  );
}
