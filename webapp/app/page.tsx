import Link from "next/link";
import {
  AppShell,
  HomeHeaderActions,
  PageFrame,
  SiteFooter,
} from "@/components/AppShell";
import { HeroPreview } from "@/components/HeroPreview";
import { IconHint, IconLock, IconTwin, IconUpload } from "@/components/Icons";

export default function Home() {
  return (
    <AppShell headerRight={<HomeHeaderActions />}>
      <main>
        <PageFrame className="pb-16 pt-10 sm:pt-14">
          {/* Hero: one composition: brand, headline, support, CTAs, visual */}
          <section className="grid items-center gap-10 lg:grid-cols-[1.1fr_0.9fr] lg:gap-14">
            <div>
              <p className="font-serif text-3xl font-semibold tracking-tight text-[var(--color-ink)] sm:text-4xl">
                CEAL
              </p>
              <p className="type-eyebrow text-[var(--accent)]">
                Can&apos;t Escape Actual Learning
              </p>
              <h1 className="type-h1 mt-6 max-w-xl text-[var(--color-ink)]">
                Homework help that won&apos;t do the homework for you.
              </h1>
              <p className="type-lead mt-4 max-w-md">
                Progressive hints and twin practice for grades 5 to 9. The final
                answer stays behind a parent PIN.
              </p>
              <div className="mt-8 flex flex-wrap gap-3">
                <Link href="/signup" className="btn btn-primary btn-lg">
                  Start learning
                </Link>
                <Link href="/for-parents" className="btn btn-secondary btn-lg">
                  I&apos;m a parent
                </Link>
                <Link href="/topics" className="btn btn-secondary btn-lg">
                  See what topics we cover
                </Link>
              </div>
              <p className="mt-5 text-sm text-[var(--color-muted)]">
                Already have an account?{" "}
                <Link href="/login" className="link-text">
                  Sign in
                </Link>
              </p>
            </div>

            <div className="flex justify-center lg:justify-end">
              <HeroPreview />
            </div>
          </section>

          {/* Single how-it-works strip: no duplicate feature grid */}
          <section className="mt-20 border-t border-[var(--color-line)] pt-12">
            <p className="type-eyebrow text-[var(--color-ink-muted)]">
              How it works
            </p>
            <h2 className="type-h2 mt-2 max-w-lg sm:text-[30px] sm:leading-[38px]">
              Ask. Get nudged. Prove it. The PIN unlocks.
            </h2>
            <div className="mt-10 grid gap-8 sm:grid-cols-2 lg:grid-cols-4">
              <How
                icon={<IconUpload size={20} />}
                title="Ask or upload"
                body="Type a problem or attach a printed worksheet photo."
              />
              <How
                icon={<IconHint size={20} />}
                title="Hints, not answers"
                body="Three progressive nudges, revealed one at a time."
              />
              <How
                icon={<IconTwin size={20} />}
                title="Practice twins"
                body="Fresh lookalikes so the method actually sticks."
              />
              <How
                icon={<IconLock size={20} />}
                title="PIN unlock"
                body="A 4-digit PIN reveals the worked solution when needed."
                solution
              />
            </div>
          </section>
        </PageFrame>
      </main>
      <SiteFooter />
    </AppShell>
  );
}

function How({
  icon,
  title,
  body,
  solution = false,
}: {
  icon: React.ReactNode;
  title: string;
  body: string;
  solution?: boolean;
}) {
  return (
    <div
      className={`card-editorial ${solution ? "card-editorial--solution" : "card-editorial--accent"}`}
    >
      <div
        className="mb-4 grid h-10 w-10 place-items-center rounded-xl"
        style={{
          background: solution
            ? "var(--color-secondary-50)"
            : "var(--accent-soft)",
          color: solution
            ? "var(--color-secondary-700)"
            : "var(--accent-deep)",
        }}
      >
        {icon}
      </div>
      <h3>{title}</h3>
      <p>{body}</p>
    </div>
  );
}
