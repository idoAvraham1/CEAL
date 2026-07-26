import Link from "next/link";
import {
  AppShell,
  PageFrame,
  ParentsHeaderActions,
  SiteFooter,
} from "@/components/AppShell";
import { IconCheck, IconLock, IconPin } from "@/components/Icons";

export default function ForParentsPage() {
  return (
    <AppShell atmosphere="parents" headerRight={<ParentsHeaderActions />}>
      <main>
        <PageFrame className="pb-20 pt-12 sm:pt-16">
          <p className="type-eyebrow text-[var(--color-ink-muted)]">
            For parents &amp; guardians
          </p>
          <h1 className="type-h1 mt-3 max-w-2xl text-[var(--color-ink)]">
            Help without handing over the answer.
          </h1>
          <p className="type-lead mt-5 max-w-xl">
            CEAL is built so your child practices the method. You stay in
            control of the final answer and worked solution with a 4-digit PIN.
          </p>

          <div className="mt-14 grid gap-12 md:grid-cols-2">
            <section className="card-editorial card-editorial--accent">
              <div className="mb-4 flex items-center gap-2 text-[var(--accent)]">
                <IconCheck size={18} />
                <h2 className="type-h3 text-[var(--color-ink)]">
                  What your child sees
                </h2>
              </div>
              <ul className="space-y-3 text-[15px] leading-relaxed text-[var(--color-muted)]">
                <li>Progressive hints, one at a time. Never the final answer.</li>
                <li>Practice “twins” that look like the original problem</li>
                <li>Friendly coaching for questions that aren’t homework dumps</li>
              </ul>
            </section>

            <section className="card-editorial card-editorial--solution">
              <div className="mb-4 flex items-center gap-2 text-[var(--color-secondary-500)]">
                <IconLock size={18} />
                <h2 className="type-h3 text-[var(--color-ink)]">
                  What you unlock with the PIN
                </h2>
              </div>
              <ul className="space-y-3 text-[15px] leading-relaxed text-[var(--color-muted)]">
                <li>The final answer for the problem</li>
                <li>A full worked solution, step by step</li>
                <li>Teaching notes and misconceptions the coach targeted</li>
              </ul>
            </section>
          </div>

          <section className="card-editorial card-editorial--solution mt-14">
            <div className="flex items-start gap-4">
              <div
                className="grid h-12 w-12 shrink-0 place-items-center rounded-xl text-white"
                style={{ background: "var(--color-lock)" }}
              >
                <IconPin size={22} />
              </div>
              <div>
                <h2 className="type-h3">
                  How the PIN works
                </h2>
                <p className="type-body mt-2 max-w-2xl text-[var(--color-ink-muted)]">
                  You set a 4-digit PIN when you create the account. It unlocks
                  the full solution panel inside a coaching session. Right now
                  the PIN is checked in the browser and a server-side check is
                  coming. The point is simple: stop the “just tell me the
                  answer” loop while still supporting your child.
                </p>
              </div>
            </div>
          </section>

          <div className="mt-12 flex flex-wrap gap-3">
            <Link href="/signup" className="btn btn-solution btn-lg">
              Create a student account
            </Link>
            <Link href="/login" className="btn btn-secondary btn-lg">
              Sign in
            </Link>
            <Link href="/topics" className="btn btn-secondary btn-lg">
              See what topics we cover
            </Link>
          </div>
        </PageFrame>
      </main>
      <SiteFooter />
    </AppShell>
  );
}
