"use client";

import { useEffect, useId, useRef, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAuth } from "@/lib/auth";
import { Avatar } from "@/components/Avatar";

export function AccountMenu() {
  const { profile, signOut } = useAuth();
  const pathname = usePathname();
  const [open, setOpen] = useState(false);
  const [menuPath, setMenuPath] = useState(pathname);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const panelRef = useRef<HTMLDivElement>(null);
  const itemRefs = useRef<(HTMLAnchorElement | HTMLButtonElement | null)[]>([]);
  const panelId = useId();
  const name = profile?.display_name ?? null;
  const grade = profile?.grade;

  // Close on route change (adjust state during render; no effect needed).
  if (menuPath !== pathname) {
    setMenuPath(pathname);
    setOpen(false);
  }
  useEffect(() => {
    if (!open) return;

    function onPointerDown(e: PointerEvent) {
      const t = e.target as Node;
      if (
        panelRef.current?.contains(t) ||
        triggerRef.current?.contains(t)
      ) {
        return;
      }
      setOpen(false);
    }

    function onKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") {
        e.preventDefault();
        setOpen(false);
        triggerRef.current?.focus();
        return;
      }

      const items = itemRefs.current.filter(Boolean) as (
        | HTMLAnchorElement
        | HTMLButtonElement
      )[];
      if (items.length === 0) return;
      const idx = items.findIndex((el) => el === document.activeElement);

      if (e.key === "ArrowDown") {
        e.preventDefault();
        const next = idx < 0 ? 0 : (idx + 1) % items.length;
        items[next]?.focus();
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        const next =
          idx < 0 ? items.length - 1 : (idx - 1 + items.length) % items.length;
        items[next]?.focus();
      } else if (e.key === "Home") {
        e.preventDefault();
        items[0]?.focus();
      } else if (e.key === "End") {
        e.preventDefault();
        items[items.length - 1]?.focus();
      }
    }

    document.addEventListener("pointerdown", onPointerDown);
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("pointerdown", onPointerDown);
      document.removeEventListener("keydown", onKeyDown);
    };
  }, [open]);

  async function handleSignOut() {
    setOpen(false);
    await signOut();
    window.location.assign("/");
  }

  return (
    <div className="relative">
      <button
        ref={triggerRef}
        type="button"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-controls={panelId}
        className="account-menu-trigger inline-flex items-center gap-2 rounded-full border transition-colors"
        style={{
          height: 36,
          padding: "4px 10px 4px 4px",
          borderColor: open ? "#12726B" : "#DFD8C9",
          background: open ? "#E8F3F1" : "#FFFFFF",
        }}
        onClick={() => setOpen((v) => !v)}
        onMouseEnter={(e) => {
          if (open) return;
          e.currentTarget.style.background = "#FAF8F2";
          e.currentTarget.style.borderColor = "#9FCDC7";
        }}
        onMouseLeave={(e) => {
          if (open) return;
          e.currentTarget.style.background = "#FFFFFF";
          e.currentTarget.style.borderColor = "#DFD8C9";
        }}
      >
        <Avatar name={name} size={28} />
        {name && (
          <span
            className="hidden text-[13px] font-medium sm:inline"
            style={{ color: "var(--color-ink)" }}
          >
            {name}
          </span>
        )}
        <Chevron open={open} />
      </button>

      {open && (
        <div
          ref={panelRef}
          id={panelId}
          role="menu"
          className="account-menu-panel absolute right-0 z-50"
          style={{
            top: "calc(100% + 8px)",
            width: 224,
            background: "#FFFFFF",
            border: "1px solid #DFD8C9",
            borderRadius: 12,
            boxShadow: "var(--shadow-float)",
            padding: 6,
          }}
        >
          <div
            style={{
              padding: "10px 10px 12px",
              borderBottom: "1px solid var(--color-line)",
              marginBottom: 6,
            }}
          >
            <div
              className="text-[14px] font-semibold"
              style={{ color: "var(--color-ink)" }}
            >
              {name || "Student"}
            </div>
            {grade != null && (
              <div
                className="text-[12px]"
                style={{ color: "var(--color-ink-muted)" }}
              >
                Grade {grade}
              </div>
            )}
          </div>

          <Link
            href="/for-parents"
            role="menuitem"
            ref={(el) => {
              itemRefs.current[0] = el;
            }}
            className="account-menu-item"
            onClick={() => setOpen(false)}
          >
            For parents
          </Link>

          <button
            type="button"
            role="menuitem"
            ref={(el) => {
              itemRefs.current[1] = el;
            }}
            className="account-menu-item account-menu-item--signout"
            onClick={handleSignOut}
          >
            Sign out
          </button>
        </div>
      )}
    </div>
  );
}

function Chevron({ open }: { open: boolean }) {
  return (
    <svg
      width="14"
      height="14"
      viewBox="0 0 24 24"
      fill="none"
      aria-hidden
      style={{
        color: "var(--color-ink-faint)",
        transform: open ? "rotate(180deg)" : "rotate(0deg)",
        transition: "transform 120ms ease",
      }}
    >
      <path
        d="M6 9l6 6 6-6"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}
