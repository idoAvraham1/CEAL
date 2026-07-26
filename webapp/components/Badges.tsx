import type { SessionResponse } from "@/lib/types";
import { IconCheck, IconHint } from "@/components/Icons";

/** Kid-facing badges only: never expose grounding/session internals. */
export function Badges({ session }: { session: SessionResponse }) {
  return (
    <div className="mt-2 flex flex-wrap items-center gap-1.5">
      <span className="ceal-badge">{session.skill.replace(/_/g, " ")}</span>
      {session.spoil_check_passed && (
        <span className="ceal-badge ceal-badge-ok inline-flex items-center gap-1.5">
          <IconCheck size={12} />
          Hints stay spoiler-free
        </span>
      )}
      {session.rag_hit && (
        <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold text-[var(--color-muted)]">
          <IconHint size={12} />
          Coached for this skill
        </span>
      )}
    </div>
  );
}
