"use client";

import { useEffect } from "react";
import { useAuth } from "@/lib/auth";

/**
 * Client-side gate for pages that need a signed-in user.
 * Uses the browser Supabase session (which we know is set correctly).
 */
export function RequireAuth({ children }: { children: React.ReactNode }) {
  const { loading, session, configured } = useAuth();

  useEffect(() => {
    if (loading) return;
    // If Supabase isn't configured, allow through so mock/dev UI still works.
    if (!configured) return;
    if (!session) {
      const next = encodeURIComponent(
        window.location.pathname + window.location.search,
      );
      window.location.assign(`/login?next=${next}`);
    }
  }, [loading, session, configured]);

  if (!configured) return <>{children}</>;
  if (loading) {
    return (
      <div className="flex flex-1 items-center justify-center p-12 text-sm text-[var(--color-muted)]">
        Checking your session…
      </div>
    );
  }
  if (!session) {
    return (
      <div className="flex flex-1 items-center justify-center p-12 text-sm text-[var(--color-muted)]">
        Redirecting to sign in…
      </div>
    );
  }

  return <>{children}</>;
}
