"use client";

import { Mascot } from "@/components/Mascot";
import {
  IconCoach,
  IconHint,
  IconTwin,
  IconUpload,
  IconWorksheet,
} from "@/components/Icons";
import type { ComposerPrime } from "@/components/chat/Composer";

const PASTE_PROBLEM =
  "Danny is currently 12 years old, and his father is 40 years old. In how many years will the father's age be exactly twice (2 times) Danny's age?";

const PASTE_ATTEMPT =
  "It will take 28 years, because the difference between their ages is 40 minus 12 which is 28, so the father will be twice as old when Danny reaches that difference.";

const PHOTO_PROBLEM =
  "In a rectangle ABCD, the length of side AB is 12 cm, and the perimeter of the rectangle is 38 cm. A straight line is drawn inside the rectangle to form a square APQD (where P lies on side AB and Q lies on side CD). What is the area of the remaining rectangle PBCQ?";

const PHOTO_ATTEMPT =
  "I found the other side of the rectangle: (38 - 2×12) ÷ 2 = 7 cm. The square's side is 7. Then the leftover strip is 12 − 7 = 5 cm wide, so I did 5 × 12 = 60 for the area — but that still feels wrong and I'm stuck.";

const PERCENTS_CHAT = "What is 20% of 80? I got stuck.";

const WARMUP_CHAT = "What's a good way to practice for a math quiz?";

/** Example worksheet image in /public (filename as saved). */
const EXAMPLE_PHOTO_URL = "/probem.png";

type Starter = {
  icon: typeof IconWorksheet;
  label: string;
  blurb: string;
  coachBadge?: boolean;
  build: () => Promise<ComposerPrime> | ComposerPrime;
};

const STARTERS: Starter[] = [
  {
    icon: IconWorksheet,
    label: "Paste a problem",
    blurb: "Drop the question. We'll coach the method.",
    coachBadge: true,
    build: () => ({
      coachMode: true,
      text: PASTE_PROBLEM,
      attempt: PASTE_ATTEMPT,
      file: null,
    }),
  },
  {
    icon: IconUpload,
    label: "Worksheet photo",
    blurb: "Attach a printed page, then tell us what you tried.",
    coachBadge: true,
    build: async () => {
      const file = await loadExamplePhoto();
      return {
        coachMode: true,
        text: PHOTO_PROBLEM,
        attempt: PHOTO_ATTEMPT,
        file,
      };
    },
  },
  {
    icon: IconHint,
    label: "Stuck on percents",
    blurb: "Ask in chat first. Coach when you want the hints desk.",
    build: () => ({
      coachMode: false,
      text: PERCENTS_CHAT,
      attempt: "",
      file: null,
    }),
  },
  {
    icon: IconTwin,
    label: "Warm-up chat",
    blurb: "Ask Rad anything study-related.",
    build: () => ({
      coachMode: false,
      text: WARMUP_CHAT,
      attempt: "",
      file: null,
    }),
  },
];

async function loadExamplePhoto(): Promise<File | null> {
  try {
    const res = await fetch(EXAMPLE_PHOTO_URL);
    if (!res.ok) return null;
    const blob = await res.blob();
    return new File([blob], "worksheet-example.png", {
      type: blob.type || "image/png",
    });
  } catch {
    return null;
  }
}

export function ChatEmptyState({
  onPrime,
}: {
  onPrime: (payload: ComposerPrime) => void;
}) {
  return (
    <div className="flex flex-1 flex-col px-1 py-6 sm:px-2">
      <div className="mb-6 flex items-end justify-between gap-4">
        <div className="max-w-lg">
          <p className="type-eyebrow text-[var(--accent)]">Your desk</p>
          <h2 className="type-h1-product mt-2">
            Can&apos;t escape actual learning.
          </h2>
          <p className="type-body mt-2 text-[var(--color-ink-muted)]">
            Pick a starter to fill the box below — nothing sends until you press{" "}
            <b>Send</b> or <b>Coach this</b>.
          </p>
        </div>
        <Mascot size={88} pose="wave" className="hidden shrink-0 sm:block" />
      </div>

      <div className="grid gap-3 sm:grid-cols-2">
        {STARTERS.map((s) => {
          const Icon = s.icon;
          return (
            <button
              key={s.label}
              type="button"
              className="desk-tile card-instrument--quiet text-left"
              onClick={() => {
                void (async () => {
                  const payload = await s.build();
                  onPrime(payload);
                })();
              }}
            >
              <div
                className="mb-3 grid h-9 w-9 place-items-center rounded-lg"
                style={{
                  background: "var(--accent-soft)",
                  color: "var(--accent-deep)",
                }}
              >
                <Icon size={18} />
              </div>
              <div className="font-bold text-[var(--color-ink)]">{s.label}</div>
              <div className="mt-1 text-sm leading-snug text-[var(--color-muted)]">
                {s.blurb}
              </div>
              {s.coachBadge ? (
                <div className="mt-3 inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wide text-[var(--accent)]">
                  <IconCoach size={12} />
                  Coach mode
                </div>
              ) : (
                <div className="mt-3 text-[11px] font-bold uppercase tracking-wide text-[var(--color-ink-faint)]">
                  Chat
                </div>
              )}
            </button>
          );
        })}
      </div>
    </div>
  );
}
