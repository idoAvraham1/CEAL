import type { SessionResponse } from "@/lib/types";
import { Badges } from "@/components/Badges";
import { HintList } from "@/components/HintList";
import { TwinWidget } from "@/components/TwinWidget";
import { ParentGate } from "@/components/ParentGate";

export function SessionCard({ session }: { session: SessionResponse }) {
  const diag = session.diagnosis?.detected ? session.diagnosis : null;

  return (
    <div className="ceal-card">
      <div className="ceal-hd">
        <h2 className="font-serif text-[18px] font-semibold">Coaching session</h2>
        <div className="mt-1 text-sm text-[var(--color-muted)]">
          {session.problem_text}
        </div>
        <Badges session={session} />
      </div>

      {diag && (
        <div className="ceal-sec">
          <h3>What went wrong</h3>
          <div className="ceal-diag">
            <b style={{ color: "var(--color-warn)" }}>Spotted in your attempt:</b>{" "}
            {diag.misconception}
            <div className="mt-1 text-xs text-[var(--color-muted)]">
              → Hint {diag.addressed_in_hint} is tailored to this.
            </div>
          </div>
        </div>
      )}

      <div className="ceal-sec">
        <h3>Hints (reveal one at a time)</h3>
        <HintList hints={session.hints} />
      </div>

      <div className="ceal-sec">
        <h3>Practice twins</h3>
        {session.practice_twins.map((t, i) => (
          <TwinWidget key={i} twin={t} />
        ))}
      </div>

      <ParentGate session={session} />

      <div className="px-[18px] py-2.5 text-[11px] text-[var(--color-muted)]">
        session_id {session.session_id}
      </div>
    </div>
  );
}
