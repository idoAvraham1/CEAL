import Link from "next/link";
import { Mascot } from "@/components/Mascot";

export function SiteHeader({
  right,
  left,
  width = "page",
}: {
  right: React.ReactNode;
  left?: React.ReactNode;
  width?: "page" | "thread";
}) {
  const shellClass =
    width === "thread"
      ? "mx-auto flex h-11 w-full max-w-3xl items-center justify-between px-3 sm:px-4"
      : "mx-auto flex h-11 w-full max-w-[1120px] items-center justify-between px-5 sm:px-8";

  return (
    <header
      className="sticky top-0 z-30 shrink-0 border-b backdrop-blur-[12px]"
      style={{
        background: "rgba(244, 241, 234, 0.85)",
        borderColor: "#DFD8C9",
      }}
    >
      <div className={shellClass}>
        <div className="flex items-center gap-1.5">
          {left}
          <Link href="/" className="flex items-center gap-2">
            <Mascot size={26} pose="idle" animate />
            <span className="font-serif text-[17px] font-semibold tracking-tight">
              CEAL
            </span>
          </Link>
        </div>
        {right}
      </div>
    </header>
  );
}

export function MobileMenuButton({ onClick }: { onClick: () => void }) {
  return (
    <button
      type="button"
      aria-label="Open chat history"
      className="-ml-1 rounded-lg p-1.5 text-[var(--color-ink)] hover:bg-[var(--color-line)]/40 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-primary-500)] md:hidden"
      onClick={onClick}
    >
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden>
        <path
          d="M4 6h16M4 12h16M4 18h16"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
        />
      </svg>
    </button>
  );
}
