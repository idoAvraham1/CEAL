import { NextResponse } from "next/server";
import { MOCK_SESSION } from "@/lib/mockSession";

// Server proxy to the n8n webhook. Keeps the webhook URL server-side and avoids
// browser CORS. Falls back to a mock session when USE_MOCK is on or the webhook
// is unset/unreachable, so the UI stays playable offline.

export async function POST(request: Request) {
  const useMock =
    process.env.NEXT_PUBLIC_USE_MOCK === "true" ||
    process.env.USE_MOCK === "true";
  const webhookUrl = process.env.N8N_WEBHOOK_URL;

  let body: { text?: string; attempt?: string | null; grade?: number | null };
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ error: "Invalid JSON body." }, { status: 400 });
  }

  const text = (body.text ?? "").toString().trim();
  if (!text) {
    return NextResponse.json(
      { error: "A problem text is required." },
      { status: 400 },
    );
  }

  if (useMock || !webhookUrl) {
    return NextResponse.json({
      ...MOCK_SESSION,
      problem_text: text,
    });
  }

  try {
    const upstream = await fetch(webhookUrl, {
      method: "POST",
      headers: { "content-type": "application/json" },
      // The webhook expects { text, attempt }. grade is forwarded for future
      // grade-aware RAG (the flow currently ignores it).
      body: JSON.stringify({
        text,
        attempt: body.attempt ?? null,
        grade: body.grade ?? null,
      }),
      signal: AbortSignal.timeout(90_000),
    });

    if (!upstream.ok) {
      const detail = await upstream.text().catch(() => "");
      return NextResponse.json(
        { error: `Webhook returned ${upstream.status}.`, detail },
        { status: 502 },
      );
    }

    const data = await upstream.json();
    return NextResponse.json(data);
  } catch (err) {
    const message = err instanceof Error ? err.message : "Unknown error";
    return NextResponse.json(
      { error: `Could not reach the n8n webhook: ${message}` },
      { status: 502 },
    );
  }
}
