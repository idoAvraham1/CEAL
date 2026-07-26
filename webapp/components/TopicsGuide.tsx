"use client";

import { useId, useState } from "react";
import { IconCheck } from "@/components/Icons";
import {
  CURRICULUM_BY_GRADE,
  coveredCount,
  type GradeBand,
} from "@/lib/curriculumTopics";

const GRADES: GradeBand[] = [5, 6, 7, 8, 9];

export function TopicsGuide() {
  const [grade, setGrade] = useState<GradeBand>(5);
  const baseId = useId();
  const topics = CURRICULUM_BY_GRADE[grade];
  const covered = coveredCount(topics);
  const total = topics.length;

  return (
    <div className="mt-12">
      <div
        className="topics-grade-tabs"
        role="tablist"
        aria-label="Choose a grade"
      >
        {GRADES.map((g) => {
          const selected = g === grade;
          return (
            <button
              key={g}
              type="button"
              role="tab"
              id={`${baseId}-tab-${g}`}
              aria-selected={selected}
              aria-controls={`${baseId}-panel-${g}`}
              className={`topics-grade-tab${selected ? " is-active" : ""}`}
              onClick={() => setGrade(g)}
            >
              <span className="topics-grade-tab__short">{g}</span>
              <span className="topics-grade-tab__full">Grade {g}</span>
            </button>
          );
        })}
      </div>

      <div
        role="tabpanel"
        id={`${baseId}-panel-${grade}`}
        aria-labelledby={`${baseId}-tab-${grade}`}
        className="topics-panel mt-5"
        key={grade}
      >
        <div className="mb-3 flex flex-wrap items-baseline gap-x-3 gap-y-1">
          <h2 className="type-h3 text-[var(--color-ink)]">Grade {grade}</h2>
          <p className="text-sm text-[var(--color-ink-faint)]">
            {covered === total
              ? `${covered} topics covered`
              : `${covered} of ${total} topics covered`}
          </p>
        </div>

        <div className="card-instrument">
          <ul className="divide-y divide-[var(--color-line)] px-4 sm:px-5">
            {topics.map((topic) => (
              <li
                key={`${grade}-${topic.title}`}
                className="flex items-start gap-3 py-4"
              >
                <span
                  className={`mt-0.5 grid h-7 w-7 shrink-0 place-items-center rounded-lg ${
                    topic.status === "covered"
                      ? "bg-[var(--accent-soft)] text-[var(--accent-deep)]"
                      : "bg-[var(--color-paper-deep)] text-[var(--color-ink-faint)]"
                  }`}
                  aria-hidden
                >
                  {topic.status === "covered" ? (
                    <IconCheck size={14} />
                  ) : (
                    <span className="text-sm font-semibold leading-none">…</span>
                  )}
                </span>
                <div className="min-w-0 flex-1">
                  <h3
                    className={`text-[15px] font-semibold ${
                      topic.status === "covered"
                        ? "text-[var(--color-ink)]"
                        : "text-[var(--color-ink-muted)]"
                    }`}
                  >
                    {topic.title}
                  </h3>
                  <p className="mt-1 text-sm leading-relaxed text-[var(--color-muted)]">
                    {topic.blurb}
                  </p>
                  {topic.status === "pending" ? (
                    <p className="mt-1.5 text-[13px] font-medium text-[var(--color-ink-faint)]">
                      We&apos;re refining coaching here so quality stays high.
                    </p>
                  ) : null}
                </div>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
}
