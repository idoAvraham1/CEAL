import Link from "next/link";
import { AppShell, PageFrame } from "@/components/AppShell";
import { Mascot } from "@/components/Mascot";

/** Branded two-column shell for login / signup. */
export function AuthLayout({
  title,
  subtitle,
  children,
  headerRight,
}: {
  title: string;
  subtitle: string;
  children: React.ReactNode;
  headerRight: React.ReactNode;
}) {
  return (
    <AppShell headerRight={headerRight}>
      <PageFrame className="flex flex-1 items-center py-10 lg:py-16">
        <div
          className="grid w-full overflow-hidden border border-[var(--color-line)] bg-white lg:grid-cols-[0.95fr_1.05fr]"
          style={{
            borderRadius: "var(--elev-1-radius)",
            boxShadow: "var(--elev-1-shadow)",
          }}
        >
          <aside className="relative hidden flex-col justify-between border-r border-[var(--color-line)] bg-[linear-gradient(165deg,var(--color-surface-sunken)_0%,var(--color-primary-50)_50%,var(--color-paper)_100%)] p-10 lg:flex">
            <div>
              <Mascot size={92} pose="think" />
              <p className="mt-6 font-serif text-2xl font-semibold text-[var(--color-ink)]">
                CEAL
              </p>
              <h2 className="mt-2 font-serif text-3xl font-semibold leading-tight text-[var(--color-ink)]">
                Hints and practice, never the answer.
              </h2>
              <p className="mt-4 max-w-sm text-[15px] leading-relaxed text-[var(--color-muted)]">
                You work the method. A 4-digit parent PIN unlocks the
                worked solution. Can&apos;t escape actual learning.
              </p>
            </div>
            <p className="text-sm text-[var(--color-muted)]">
              Grades 5–9 · English V1
            </p>
          </aside>

          <div className="p-7 sm:p-10">
            <Link href="/" className="mb-6 flex items-center gap-2 lg:hidden">
              <Mascot size={34} pose="idle" />
              <span className="font-serif text-xl font-semibold">CEAL</span>
            </Link>
            <h1 className="type-h1-product">
              {title}
            </h1>
            <p className="type-body mb-6 mt-2 text-[var(--color-ink-muted)]">
              {subtitle}
            </p>
            {children}
          </div>
        </div>
      </PageFrame>
    </AppShell>
  );
}

export function ConfigWarning() {
  return (
    <div className="rounded-xl border border-[#f0d9b5] bg-[var(--color-warn-soft)] p-3 text-xs text-[var(--color-warn)]">
      Supabase isn&apos;t configured yet. Add your keys to{" "}
      <code>.env.local</code> to enable real accounts.
    </div>
  );
}
