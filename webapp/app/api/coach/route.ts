import { NextResponse } from "next/server";
import { MOCK_SESSION } from "@/lib/mockSession";
import type { SessionRevision } from "@/lib/types";

function parseRevision(raw: unknown): SessionRevision | null {
  if (!raw || typeof raw !== "object") return null;
  const r = raw as Record<string, unknown>;
  if (r.reason !== "guardrail_failed" && r.reason !== "user_stuck") return null;
  const findings = Array.isArray(r.findings) ? r.findings : [];
  return {
    reason: r.reason,
    findings: findings
      .filter((f): f is Record<string, unknown> => f && typeof f === "object")
      .map((f) => ({
        rule: String(f.rule ?? "user_feedback"),
        severity: String(f.severity ?? "info"),
        message: String(f.message ?? ""),
        where: f.where != null ? String(f.where) : null,
      }))
      .filter((f) => f.message.trim()),
    prior_session_id:
      r.prior_session_id != null ? String(r.prior_session_id) : null,
    hints_seen:
      typeof r.hints_seen === "number"
        ? r.hints_seen
        : r.hints_seen != null
          ? Number(r.hints_seen)
          : null,
    generation:
      typeof r.generation === "number"
        ? r.generation
        : r.generation != null
          ? Number(r.generation)
          : 1,
  };
}

export async function POST(request: Request) {
  const useMock =
    process.env.NEXT_PUBLIC_USE_MOCK === "true" ||
    process.env.USE_MOCK === "true";
  const webhookUrl = process.env.N8N_WEBHOOK_URL;

  const contentType = request.headers.get("content-type") || "";
  const isMultipart = contentType.includes("multipart/form-data");

  let text = "";
  let attempt: string | null = null;
  let grade: number | null = null;
  let file: File | null = null;
  let revision: SessionRevision | null = null;

  if (isMultipart) {
    const form = await request.formData();
    text = String(form.get("text") ?? "").trim();
    const attemptRaw = form.get("attempt");
    attempt =
      attemptRaw != null && String(attemptRaw).trim()
        ? String(attemptRaw).trim()
        : null;
    const gradeRaw = form.get("grade");
    grade =
      gradeRaw != null && String(gradeRaw).trim()
        ? Number(gradeRaw)
        : null;
    const maybeFile = form.get("file");
    if (maybeFile instanceof File && maybeFile.size > 0) {
      file = maybeFile;
    }
    const revRaw = form.get("revision");
    if (typeof revRaw === "string" && revRaw.trim()) {
      try {
        revision = parseRevision(JSON.parse(revRaw));
      } catch {
        revision = null;
      }
    }
  } else {
    let body: {
      text?: string;
      attempt?: string | null;
      grade?: number | null;
      revision?: unknown;
    };
    try {
      body = await request.json();
    } catch {
      return NextResponse.json({ error: "Invalid JSON body." }, { status: 400 });
    }
    // Prefer `text`. If a client mistakenly sends problem_text only, map it
    // and warn: webhook Prep Typed expects `text`.
    if (body.text == null && (body as { problem_text?: string }).problem_text) {
      console.warn(
        "[ceal/coach] received problem_text without text: mapping to text",
      );
      text = String((body as { problem_text?: string }).problem_text).trim();
    } else {
      text = (body.text ?? "").toString().trim();
    }
    attempt = body.attempt ?? null;
    grade = body.grade ?? null;
    revision = parseRevision(body.revision);
  }

  if (!text && !file) {
    return NextResponse.json(
      { error: "A problem text or image file is required." },
      { status: 400 },
    );
  }

  console.info("[ceal/coach] outbound fields", {
    mode: file ? "multipart" : "json",
    hasText: Boolean(text),
    hasAttempt: Boolean(attempt),
    hasRevision: Boolean(revision),
    revisionReason: revision?.reason ?? null,
    textPreview: text.slice(0, 80),
  });

  if (useMock || !webhookUrl) {
    if (file && !text) {
      return NextResponse.json({
        ...MOCK_SESSION,
        problem_text: "(from photo) What is 20% of 80?",
      });
    }
    if (revision?.reason === "user_stuck") {
      return NextResponse.json({
        ...MOCK_SESSION,
        session_id: `mock-rev-${Date.now()}`,
        problem_text: text || MOCK_SESSION.problem_text,
        revision_of: revision.prior_session_id ?? MOCK_SESSION.session_id,
        revision_reason: "user_stuck" as const,
        revision_generation: revision.generation ?? 1,
        hints: MOCK_SESSION.hints.map((h, i) =>
          i === 0
            ? {
                ...h,
                targets_mistake: true,
                text:
                  "You said something still doesn't click — let's rebuild the first step of the method without rushing to the answer.",
              }
            : h,
        ),
      });
    }
    return NextResponse.json({
      ...MOCK_SESSION,
      problem_text: text || MOCK_SESSION.problem_text,
    });
  }

  try {
    let upstream: Response;
    if (file) {
      const form = new FormData();
      form.append("file", file, file.name || "homework.png");
      if (attempt) form.append("attempt", attempt);
      if (grade != null && !Number.isNaN(grade)) {
        form.append("grade", String(grade));
      }
      if (text) form.append("text", text);
      if (revision) form.append("revision", JSON.stringify(revision));
      upstream = await fetch(webhookUrl, {
        method: "POST",
        body: form,
        signal: AbortSignal.timeout(240_000),
      });
    } else {
      upstream = await fetch(webhookUrl, {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({
          text,
          attempt: attempt ?? null,
          grade: grade ?? null,
          revision: revision ?? null,
        }),
        signal: AbortSignal.timeout(240_000),
      });
    }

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
