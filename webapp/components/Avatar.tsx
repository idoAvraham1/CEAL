/** Circular avatar: initial letter, or CEAL radical glyph as fallback. */

function RadicalGlyph({ size }: { size: number }) {
  return (
    <svg
      width={size * 0.55}
      height={size * 0.55}
      viewBox="0 0 24 24"
      fill="none"
      aria-hidden
    >
      <path
        d="M4 6h12M10 6v14M10 10h8l-2 4"
        stroke="#FFFFFF"
        strokeWidth="2.4"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export function Avatar({
  name,
  size = 28,
}: {
  name?: string | null;
  size?: 24 | 28 | 32 | 40;
}) {
  const initial =
    name && name.trim().length > 0
      ? Array.from(name.trim())[0]?.toUpperCase() ?? null
      : null;
  const fontSize = Math.round(size * 0.46);
  const labeled = Boolean(name && name.trim());

  return (
    <span
      className="inline-flex shrink-0 items-center justify-center overflow-hidden rounded-full font-semibold text-white"
      style={{
        width: size,
        height: size,
        background: "var(--color-primary-500)",
        fontFamily: "var(--font-sans)",
        fontSize,
        fontWeight: 600,
      }}
      aria-hidden={labeled ? true : undefined}
      role={labeled ? undefined : "img"}
      aria-label={labeled ? undefined : name || "CEAL"}
    >
      {initial ? initial : <RadicalGlyph size={size} />}
    </span>
  );
}
