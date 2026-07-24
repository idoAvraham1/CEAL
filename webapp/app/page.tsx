import Link from "next/link";
import Image from "next/image";
import { Mascot } from "@/components/Mascot";
import { SessionCard } from "@/components/SessionCard";
import { MOCK_SESSION } from "@/lib/mockSession";

export default function Home() {
  return (
    <div className="flex flex-1 flex-col">
      <SiteHeader />

      <main className="mx-auto w-full max-w-6xl px-6 pb-24 pt-10">
        {/* Hero */}
        <section className="grid items-center gap-10 md:grid-cols-2 md:gap-12">
          <div>
            <span className="ceal-badge">Math coach · grades 5–9</span>
            <h1 className="mt-4 font-serif text-4xl font-semibold leading-[1.08] tracking-tight sm:text-5xl">
              Homework help that
              <span className="text-[var(--accent)]"> won&apos;t do the
              homework</span> for you.
            </h1>
            <p className="mt-4 max-w-md text-lg leading-relaxed text-[var(--color-muted)]">
              CEAL coaches with progressive hints and practice problems — and
              keeps the final answer parent-only. Actual learning, no spoilers.
            </p>
            <div className="mt-7 flex flex-wrap gap-3">
              <Link href="/signup" className="btn-accent text-[15px]">
                Start learning
              </Link>
              <Link href="/signup?role=parent" className="btn-ghost text-[15px]">
                I&apos;m a parent
              </Link>
            </div>
            <p className="mt-4 text-sm text-[var(--color-muted)]">
              Already have an account?{" "}
              <Link href="/login" className="font-semibold text-[var(--accent)]">
                Sign in
              </Link>
            </p>
          </div>

          <div className="flex flex-col items-center">
            <Image
              src="/mascot.png"
              alt="Rad, the CEAL study buddy"
              width={150}
              height={150}
              priority
              className="mb-[-8px] h-[150px] w-[150px] object-contain"
            />
            <div className="w-full max-w-md">
              <SessionCard session={MOCK_SESSION} />
            </div>
            <p className="mt-3 text-xs text-[var(--color-muted)]">
              A real session preview — try unlocking the parent panel.
            </p>
          </div>
        </section>

        {/* Feature row */}
        <section className="mt-24 grid gap-5 sm:grid-cols-3">
          <Feature
            title="Progressive hints"
            body="Three levels that nudge toward the method — revealed one at a time, never the answer."
          />
          <Feature
            title="Practice twins"
            body="Fresh problems just like the original so kids prove they actually get it."
          />
          <Feature
            title="Parent-only answers"
            body="A 4-digit code reveals the worked solution and teaching notes for grown-ups."
          />
        </section>
      </main>

      <SiteFooter />
    </div>
  );
}

function SiteHeader() {
  return (
    <header className="mx-auto flex w-full max-w-6xl items-center justify-between px-6 py-5">
      <Link href="/" className="flex items-center gap-2">
        <Mascot size={34} />
        <span className="font-serif text-xl font-semibold">CEAL</span>
      </Link>
      <Link href="/login" className="btn-ghost text-sm">
        Sign in
      </Link>
    </header>
  );
}

function Feature({ title, body }: { title: string; body: string }) {
  return (
    <div className="rounded-2xl border border-[var(--color-line)] bg-[var(--color-card)] p-5">
      <h3 className="font-serif text-lg font-semibold">{title}</h3>
      <p className="mt-1.5 text-sm leading-relaxed text-[var(--color-muted)]">
        {body}
      </p>
    </div>
  );
}

function SiteFooter() {
  return (
    <footer className="mx-auto w-full max-w-6xl px-6 py-8 text-xs text-[var(--color-muted)]">
      CEAL — Can&apos;t Escape Actual Learning
    </footer>
  );
}
