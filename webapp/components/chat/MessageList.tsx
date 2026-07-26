"use client";

import type { SessionResponse } from "@/lib/types";
import { SessionCard } from "@/components/SessionCard";
import { MathText } from "@/components/MathText";
import { Mascot } from "@/components/Mascot";
import { MarkdownMessage } from "@/components/chat/MarkdownMessage";
import type { ThreadMessage } from "@/components/chat/types";

export function MessageList({
  messages,
  onSessionStuck,
  stuckBusy = false,
}: {
  messages: ThreadMessage[];
  onSessionStuck?: (
    session: SessionResponse,
    feedback: string,
    hintsSeen: number,
  ) => void;
  stuckBusy?: boolean;
}) {
  return (
    <div className="flex flex-col gap-2.5 py-1">
      {messages.map((m) => {
        if (m.kind === "user") {
          return (
            <div key={m.id} className="flex flex-col items-end gap-2">
              {m.imageUrl && (
                // eslint-disable-next-line @next/next/no-img-element
                <img
                  src={m.imageUrl}
                  alt="Uploaded exercise"
                  className="max-h-48 max-w-[min(85%,320px)] rounded-2xl border border-[var(--color-line)] object-cover shadow-sm"
                />
              )}
              {(m.text || m.attempt) && (
                <div className="bubble-user">
                  <MathText
                    text={m.text || (m.imageUrl ? "Worksheet photo" : "")}
                  />
                  {m.attempt ? (
                    <div className="attempt-sub">Tried: {m.attempt}</div>
                  ) : null}
                </div>
              )}
            </div>
          );
        }
        if (m.kind === "assistant") {
          return (
            <div key={m.id} className="bubble-assistant">
              <MarkdownMessage text={m.text} />
            </div>
          );
        }
        if (m.kind === "refusal") {
          return (
            <div key={m.id} className="flex items-start gap-3">
              <Mascot size={40} pose="stuck" className="shrink-0" />
              <div className="bubble-refusal">
                {m.reason && (
                  <div className="mb-1 text-xs font-bold uppercase tracking-wide text-[var(--color-warn)]">
                    {m.reason}
                  </div>
                )}
                <MarkdownMessage text={m.text} />
              </div>
            </div>
          );
        }
        if (m.kind === "session") {
          return (
            <div key={m.id} className="w-full max-w-2xl self-start">
              <SessionCard
                session={m.session}
                stuckBusy={stuckBusy}
                onStuck={
                  onSessionStuck
                    ? (feedback, hintsSeen) =>
                        onSessionStuck(m.session, feedback, hintsSeen)
                    : undefined
                }
              />
            </div>
          );
        }
        return (
          <div
            key={m.id}
            className="self-center rounded-full bg-white/70 px-3 py-1 text-xs text-[var(--color-muted)]"
          >
            {m.text}
          </div>
        );
      })}
    </div>
  );
}
