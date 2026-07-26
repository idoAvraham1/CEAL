import { NextResponse } from "next/server";

const SYSTEM_PROMPT = `You are CEAL, a friendly math study buddy for students in grades 5–9.
Be warm, clear, and encouraging. Explain concepts and nudge toward the method.
NEVER give the final numerical/symbolic answer to a homework problem.
NEVER provide a full worked solution that the student can copy.
If the student asks you to "just solve it" or give the answer, refuse politely and suggest they use the "Coach this" button or upload a worksheet photo for progressive hints.
You may discuss math ideas, definitions, study tips, and general questions.

Format math for Markdown: use $...$ for inline math and $$...$$ for display equations.
Do not use \\(...\\) or \\[...\\].
Keep each math span short — one expression only. Never put English sentences inside $ or $$.
Always close every $ and $$. Example: $ax^2+bx+c=0$, then separately $$x = \\frac{-b \\pm \\sqrt{b^2-4ac}}{2a}$$.`;

type ChatMessage = { role: "user" | "assistant" | "system"; content: string };

export async function POST(request: Request) {
  let body: { messages?: ChatMessage[] };
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ error: "Invalid JSON body." }, { status: 400 });
  }

  const incoming = Array.isArray(body.messages) ? body.messages : [];
  const trimmed = incoming
    .filter(
      (m) =>
        m &&
        (m.role === "user" || m.role === "assistant") &&
        typeof m.content === "string" &&
        m.content.trim(),
    )
    .slice(-12)
    .map((m) => ({ role: m.role, content: m.content.trim() }));

  if (trimmed.length === 0) {
    return NextResponse.json(
      { error: "At least one message is required." },
      { status: 400 },
    );
  }

  const apiKey = process.env.OLLAMA_API_KEY;
  const model = process.env.OLLAMA_MODEL || "llama3.1";
  const baseUrl = (
    process.env.OLLAMA_BASE_URL || "https://ollama.com/api"
  ).replace(/\/$/, "");

  if (!apiKey) {
    const last = trimmed[trimmed.length - 1]?.content ?? "";
    return NextResponse.json({
      reply:
        `I'd love to chat about that, but Ollama Cloud isn't configured yet.\n\n` +
        `Add OLLAMA_API_KEY to webapp/.env.local (and optionally OLLAMA_MODEL), then restart.\n\n` +
        `For homework problems, use **Coach this** or attach a photo so CEAL can build a hint session.\n\n` +
        `(You asked: “${last.slice(0, 120)}${last.length > 120 ? "…" : ""}”)`,
    });
  }

  try {
    const upstream = await fetch(`${baseUrl}/chat`, {
      method: "POST",
      headers: {
        "content-type": "application/json",
        Authorization: `Bearer ${apiKey}`,
      },
      body: JSON.stringify({
        model,
        stream: false,
        messages: [{ role: "system", content: SYSTEM_PROMPT }, ...trimmed],
      }),
      signal: AbortSignal.timeout(90_000),
    });

    if (!upstream.ok) {
      const detail = await upstream.text().catch(() => "");
      return NextResponse.json(
        { error: `Ollama returned ${upstream.status}.`, detail },
        { status: 502 },
      );
    }

    const data = (await upstream.json()) as {
      message?: { content?: string };
      response?: string;
    };
    const reply =
      data.message?.content?.trim() ||
      data.response?.trim() ||
      "I blanked for a second. Try asking again?";

    return NextResponse.json({ reply });
  } catch (err) {
    const message = err instanceof Error ? err.message : "Unknown error";
    return NextResponse.json(
      { error: `Could not reach Ollama: ${message}` },
      { status: 502 },
    );
  }
}
