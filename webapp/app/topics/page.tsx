import Link from "next/link";
import type { Metadata } from "next";
import {
  AppShell,
  PageFrame,
  ParentsHeaderActions,
  SiteFooter,
} from "@/components/AppShell";
import { TopicsGuide } from "@/components/TopicsGuide";
import { MOE_LINKS } from "@/lib/curriculumTopics";

export const metadata: Metadata = {
  title: "What topics we cover · CEAL",
  description:
    "Math topics CEAL coaches for grades 5–9, grounded in Israel’s Ministry of Education curriculum.",
};

export default function TopicsPage() {
  return (
    <AppShell atmosphere="parents" headerRight={<ParentsHeaderActions />}>
      <main>
        <PageFrame className="pb-20 pt-12 sm:pt-16">
          <div className="mx-auto max-w-[720px]">
          <p className="type-eyebrow text-[var(--color-ink-muted)]">
            Curriculum guide
          </p>
          <h1 className="type-h1 mt-3 text-[var(--color-ink)]">
            What topics we cover
          </h1>
          <p className="type-lead mt-4 max-w-xl">
            Pick the grade that matches your child to see what CEAL coaches
            today.
          </p>

          <section className="card-editorial card-editorial--solution mt-10">
            <p className="text-sm font-semibold text-[var(--color-secondary-700)]">
              Grounded in the Ministry of Education curriculum
            </p>
            <p className="type-body mt-2 text-[var(--color-ink-muted)]">
              We use Israel&apos;s formal math plans for grades 5 through 9 as
              the reference for what belongs at each stage, so what CEAL coaches
              lines up with what your child is learning in school.
            </p>
            <ul className="mt-4 flex flex-col gap-2">
              {MOE_LINKS.map((link) => (
                <li key={link.href}>
                  <a
                    href={link.href}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex items-center gap-2 rounded-[var(--radius-sm)] border border-[var(--color-secondary-100)] bg-white px-3 py-2.5 text-sm font-medium text-[var(--color-secondary-700)] transition-colors hover:bg-[var(--color-secondary-50)]"
                  >
                    <span aria-hidden className="text-base leading-none">
                      ↗
                    </span>
                    {link.label}
                  </a>
                </li>
              ))}
            </ul>
          </section>

          <TopicsGuide />

          <p className="mt-12 border-t border-[var(--color-line)] pt-5 text-sm text-[var(--color-ink-faint)]">
            Topics follow Israel&apos;s Ministry of Education plans for grades
            5–9. The links above go to the official sources.
          </p>

          <div className="mt-8 flex flex-wrap gap-3">
            <Link href="/signup" className="btn btn-primary btn-lg">
              Start learning
            </Link>
            <Link href="/for-parents" className="btn btn-secondary btn-lg">
              I&apos;m a parent
            </Link>
          </div>
          </div>
        </PageFrame>
      </main>
      <SiteFooter />
    </AppShell>
  );
}
