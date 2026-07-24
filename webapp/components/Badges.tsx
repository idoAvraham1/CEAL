import type { SessionResponse } from "@/lib/types";

export function Badges({ session }: { session: SessionResponse }) {
  return (
    <div className="mt-2.5 flex flex-wrap gap-1.5">
      <span className="ceal-badge">{session.skill.replace(/_/g, " ")}</span>
      <span className="ceal-badge">grounding: {session.grounding}</span>
      {session.spoil_check_passed && (
        <span className="ceal-badge ceal-badge-ok">no-spoiler verified</span>
      )}
    </div>
  );
}
