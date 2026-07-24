// Browser-side PIN hashing (Phase 1 gate).
//
// NOTE: this is a *casual* barrier, not real security — the parent fields still
// reach the browser. Phase 2 replaces verifyParentPin() with a server "reveal"
// endpoint. We still never store the raw 4 digits: only a salted hash.

function toHex(buf: ArrayBuffer): string {
  return Array.from(new Uint8Array(buf))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

export function makeSalt(): string {
  const bytes = new Uint8Array(16);
  crypto.getRandomValues(bytes);
  return Array.from(bytes)
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

export async function hashPin(pin: string, salt: string): Promise<string> {
  const data = new TextEncoder().encode(`${salt}:${pin}`);
  const digest = await crypto.subtle.digest("SHA-256", data);
  return toHex(digest);
}

export async function verifyPin(
  pin: string,
  salt: string,
  expectedHash: string,
): Promise<boolean> {
  const got = await hashPin(pin, salt);
  return got === expectedHash;
}

export function isValidPin(pin: string): boolean {
  return /^\d{4}$/.test(pin);
}
