"use client";

import { useMemo, useState } from "react";
import type { SessionResponse } from "@/lib/types";
import { Badges } from "@/components/Badges";
import { HintList } from "@/components/HintList";
import { TwinWidget } from "@/components/TwinWidget";
import { ParentGate } from "@/components/ParentGate";
import { MathText } from "@/components/MathText";
import { IconHint, IconTwin } from "@/components/Icons";
import { Mascot } from "@/components/Mascot";

export function SessionCard({
  session,
  onStuck,
  stuckBusy = false,
}: {
  session: SessionResponse;
  onStuck?: (feedback: string, hintsSeen: number) => void;
  stuckBusy?: boolean;
}) {
  const diag = session.diagnosis?.detected ? session.diagnosis : null;
  const twinCount = session.practice_twins.length;
  const [solved, setSolved] = useState(() => new Set<number>());
  const gen = session.revision_generation ?? 0;
  const stuckEnabled = Boolean(onStuck) && gen < 2;

  const pose = useMemo(() => {
    if (solved.size >= twinCount && twinCount > 0) return "cheer" as const;
    if (diag) return "nudge" as const;
    return "think" as const;
  }, [solved.size, twinCount, diag]);

  return (
    <div className="ceal-card card-instrument">
      <div className="ceal-hd">
        <div className="flex items-start justify-between gap-2">
          <div className="min-w-0">
            <div className="type-eyebrow text-[var(--color-ink-muted)]">
              Workbook session
            </div>
            <h2 className="mt-0.5 font-serif text-[1.05rem] font-semibold leading-snug tracking-tight text-[var(--color-ink)]">
              {gen > 0
                ? "New hints · aimed at what you said"
                : "Let\u2019s work the method"}
            </h2>
          </div>
          <Mascot size={40} pose={pose} animate={pose === "cheer"} className="shrink-0" />
        </div>
        <div className="mt-2 text-[14px] leading-snug text-[var(--color-ink)]">
          <MathText text={session.problem_text} />
        </div>
        <Badges session={session} />
        {session.soft_repaired ? (
          <p className="mt-1.5 text-xs text-[var(--color-muted)]">
            We refreshed the hints to keep them spoiler-free.
          </p>
        ) : null}
      </div>

      {diag && diag.misconception.trim() ? (
        <div className="ceal-sec">
          <h3>What went sideways</h3>
          <div className="ceal-diag">
            <b style={{ color: "var(--color-warn)" }}>Spotted in your attempt:</b>{" "}
            <MathText text={diag.misconception} />
            <div className="mt-1.5 text-xs text-[var(--color-muted)]">
              Hint {diag.addressed_in_hint} is tailored to this. No spoilers.
            </div>
          </div>
        </div>
      ) : null}

      <div className="ceal-sec">
        <h3>
          <IconHint size={14} />
          Hints · one at a time
        </h3>
        <HintList
          hints={session.hints}
          onStuck={onStuck}
          stuckEnabled={stuckEnabled}
          stuckBusy={stuckBusy}
        />
      </div>

      <div className="ceal-sec">
        <div className="mb-2 flex items-center justify-between gap-3">
          <h3 className="!mb-0">
            <IconTwin size={14} />
            Practice twins
          </h3>
          <div className="font-mono-num text-xs text-[var(--color-muted)]">
            {solved.size}/{twinCount} solved
          </div>
        </div>
        <div className="mb-3 progress-track">
          <div
            className="progress-fill"
            style={{
              width: `${(solved.size / Math.max(twinCount, 1)) * 100}%`,
            }}
          />
        </div>
        {session.practice_twins.map((t, i) => (
          <TwinWidget
            key={i}
            twin={t}
            onResult={(ok) => {
              if (!ok) return;
              setSolved((prev) => {
                const next = new Set(prev);
                next.add(i);
                return next;
              });
            }}
          />
        ))}
      </div>

      <ParentGate session={session} />
    </div>
  );
}
