import type { SessionResponse } from "@/lib/types";

/** Kid-safe snapshot for session follow-up chat (no parent answers/steps). */
export function buildSessionContext(session: SessionResponse): string {
  const hints = [...session.hints]
    .sort((a, b) => a.level - b.level)
    .map((h) => `Hint ${h.level}: ${h.text}`)
    .join("\n");

  const twins = (session.practice_twins ?? [])
    .map((t, i) => `Twin ${i + 1}: ${t.problem_text}`)
    .join("\n");

  const skill =
    session.skill && session.skill !== "unknown"
      ? session.skill.replace(/_/g, " ")
      : null;

  const lines = [
    "ACTIVE COACHING SESSION (clarify this; do not rebuild):",
    `Problem: ${session.problem_text}`,
  ];
  if (skill) lines.push(`Skill: ${skill}`);
  if (hints) {
    lines.push("Hints provided to the student:");
    lines.push(hints);
  }
  if (twins) {
    lines.push("Practice twin problems (statements only):");
    lines.push(twins);
  }
  return lines.join("\n");
}

/** Latest session card in the thread, if any. */
export function latestSession(
  messages: { kind: string; session?: SessionResponse }[],
): SessionResponse | null {
  for (let i = messages.length - 1; i >= 0; i--) {
    const m = messages[i];
    if (m.kind === "session" && m.session) return m.session;
  }
  return null;
}
