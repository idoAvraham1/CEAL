import type { CoachResult } from "@/lib/types";

export interface CoachRequest {
  text: string;
  attempt?: string | null;
  grade?: number | null;
}

/**
 * Calls the Next proxy route, which forwards to the n8n webhook (or returns a
 * mock session). Throws on transport/HTTP failure so the caller can show an
 * error state.
 */
export async function requestCoaching(req: CoachRequest): Promise<CoachResult> {
  const resp = await fetch("/api/coach", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      text: req.text,
      attempt: req.attempt || null,
      grade: req.grade ?? null,
    }),
  });

  if (!resp.ok) {
    const detail = await resp.text().catch(() => "");
    throw new Error(`Coach request failed (${resp.status}). ${detail}`.trim());
  }

  return (await resp.json()) as CoachResult;
}
