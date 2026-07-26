import { IconHint, IconLock, IconTwin } from "@/components/Icons";
import { Mascot } from "@/components/Mascot";

/** Landing hero visual: workbook preview, edge-to-edge in the hero column. */
export function HeroPreview() {
  return (
    <div className="relative w-full max-w-[420px]">
      <div className="absolute -right-2 -top-12 z-10 sm:-right-4 sm:-top-14">
        <Mascot size={96} pose="wave" />
      </div>
      <div className="ceal-card card-instrument overflow-hidden">
        <div className="ceal-hd !py-5">
          <div className="text-[11px] font-bold uppercase tracking-[0.1em] text-[var(--color-muted)]">
            Live desk
          </div>
          <div className="mt-1.5 font-serif text-xl font-semibold leading-snug">
            What is 20% of 80?
          </div>
          <div className="mt-3">
            <span className="ceal-badge">percent of a number</span>
          </div>
        </div>
        <div className="ceal-sec !py-4">
          <h3>
            <IconHint size={13} />
            Hint 1 of 3
          </h3>
          <div className="ceal-hint !mb-0">
            <div className="lvl">
              <IconHint size={13} />
              Hint 1
            </div>
            <p className="mt-1.5 text-sm leading-relaxed text-[var(--color-ink)]/85">
              Percent means “per hundred.” Rewrite 20% as a decimal or a
              friendly fraction before you multiply.
            </p>
          </div>
          <div className="ceal-hint-locked mt-2 !mb-0">
            <div className="lock-meta">
              <div className="lock-icon">
                <IconLock size={14} />
              </div>
              <div>
                <div className="lock-label">Hint 2 of 3</div>
                <div className="lock-sub">Unlocks after you try Hint 1</div>
              </div>
            </div>
          </div>
        </div>
        <div className="flex items-center justify-between gap-3 border-t border-[var(--color-line)] bg-[var(--color-lock-soft)] px-5 py-4">
          <div className="flex items-center gap-2.5">
            <IconLock size={16} className="text-[var(--color-lock)]" />
            <div>
              <div className="text-sm font-bold text-[var(--color-lock)]">
                Full solution
              </div>
              <div className="text-xs text-[var(--color-muted)]">
                Needs the 4-digit parent PIN
              </div>
            </div>
          </div>
          <span className="inline-flex items-center gap-1 rounded-lg bg-[var(--color-lock)] px-3 py-2 text-xs font-bold text-white">
            <IconTwin size={12} />
            Locked
          </span>
        </div>
      </div>
    </div>
  );
}
