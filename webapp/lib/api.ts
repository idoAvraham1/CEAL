import type { CoachResult, SessionRevision } from "@/lib/types";

export interface CoachRequest {
  text?: string;
  attempt?: string | null;
  grade?: number | null;
  file?: File | null;
  revision?: SessionRevision | null;
}

export interface ChatTurn {
  role: "user" | "assistant";
  content: string;
}

/**
 * Calls the Next proxy for a coaching session (JSON or multipart image).
 */
export async function requestCoaching(req: CoachRequest): Promise<CoachResult> {
  let resp: Response;

  if (req.file) {
    const form = new FormData();
    form.append("file", req.file, req.file.name || "homework.png");
    if (req.text) form.append("text", req.text);
    if (req.attempt) form.append("attempt", req.attempt);
    if (req.grade != null) form.append("grade", String(req.grade));
    if (req.revision) {
      form.append("revision", JSON.stringify(req.revision));
    }
    resp = await fetch("/api/coach", { method: "POST", body: form });
  } else {
    resp = await fetch("/api/coach", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({
        text: req.text,
        attempt: req.attempt || null,
        grade: req.grade ?? null,
        revision: req.revision ?? null,
      }),
    });
  }

  if (!resp.ok) {
    const detail = await resp.text().catch(() => "");
    throw new Error(`Coach request failed (${resp.status}). ${detail}`.trim());
  }

  return (await resp.json()) as CoachResult;
}

/** General tutor chat via Ollama Cloud proxy. Optional sessionContext for follow-ups. */
export async function requestChat(
  messages: ChatTurn[],
  sessionContext?: string | null,
): Promise<string> {
  const resp = await fetch("/api/chat", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      messages,
      sessionContext: sessionContext?.trim() || null,
    }),
  });

  if (!resp.ok) {
    const detail = await resp.text().catch(() => "");
    throw new Error(`Chat request failed (${resp.status}). ${detail}`.trim());
  }

  const data = (await resp.json()) as { reply?: string; error?: string };
  if (!data.reply) {
    throw new Error(data.error || "Empty chat reply.");
  }
  return data.reply;
}
