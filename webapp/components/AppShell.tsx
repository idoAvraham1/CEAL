import Link from "next/link";
import { SiteHeader } from "@/components/SiteHeader";

export function PageFrame({
  children,
  className = "",
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div className={`mx-auto w-full max-w-[1120px] px-5 sm:px-8 ${className}`}>
      {children}
    </div>
  );
}

export function AppShell({
  children,
  headerRight,
  atmosphere = "app",
}: {
  children: React.ReactNode;
  headerRight: React.ReactNode;
  atmosphere?: "app" | "parents";
}) {
  return (
    <div
      className={`${atmosphere === "parents" ? "parents-atmosphere" : "app-atmosphere"} flex min-h-full flex-1 flex-col`}
    >
      <SiteHeader right={headerRight} width="page" />
      <div className="flex flex-1 flex-col">{children}</div>
    </div>
  );
}

export function SiteFooter() {
  return (
    <footer className="mt-auto border-t border-[var(--color-line)]/70">
      <PageFrame className="flex flex-col gap-1 py-8 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="font-serif text-base font-semibold text-[var(--color-ink)]">
            CEAL
          </div>
          <div className="text-sm text-[var(--color-muted)]">
            Can&apos;t Escape Actual Learning · Grades 5–9
          </div>
        </div>
        <p className="text-sm text-[var(--color-muted)]">
          Hints for students. Full solutions need the PIN.
        </p>
      </PageFrame>
    </footer>
  );
}

/** Marketing home header actions. */
export function HomeHeaderActions() {
  return (
    <div className="flex items-center gap-2">
      <Link href="/login" className="btn btn-secondary btn-sm">
        Sign in
      </Link>
      <Link href="/signup" className="btn btn-primary btn-sm">
        Start learning
      </Link>
    </div>
  );
}

/** For-parents page header actions. */
export function ParentsHeaderActions() {
  return (
    <div className="flex items-center gap-2">
      <Link href="/login" className="btn btn-secondary btn-sm">
        Sign in
      </Link>
      <Link href="/signup" className="btn btn-solution btn-sm">
        Create an account
      </Link>
    </div>
  );
}

/** Login page header actions. */
export function LoginHeaderActions() {
  return (
    <Link href="/signup" className="btn btn-secondary btn-sm">
      Create an account
    </Link>
  );
}

/** Signup page header actions. */
export function SignupHeaderActions() {
  return (
    <Link href="/login" className="btn btn-secondary btn-sm">
      Sign in
    </Link>
  );
}
