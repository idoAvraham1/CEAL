// "Rad" — CEAL's geometric study buddy. A rounded square-root tile with a calm,
// confident face. Uses the current accent color so it adapts to the grade band.

export function Mascot({
  size = 160,
  className,
}: {
  size?: number;
  className?: string;
}) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 200 200"
      fill="none"
      className={className}
      role="img"
      aria-label="Rad, the CEAL study buddy"
    >
      <defs>
        <linearGradient id="radBody" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="var(--accent)" />
          <stop offset="1" stopColor="var(--accent)" stopOpacity="0.82" />
        </linearGradient>
      </defs>

      {/* soft shadow */}
      <ellipse cx="100" cy="182" rx="52" ry="10" fill="#1b1830" opacity="0.08" />

      {/* body tile */}
      <rect
        x="34"
        y="30"
        width="132"
        height="132"
        rx="34"
        fill="url(#radBody)"
      />
      {/* highlight edge */}
      <rect
        x="34"
        y="30"
        width="132"
        height="132"
        rx="34"
        fill="none"
        stroke="#ffffff"
        strokeOpacity="0.18"
        strokeWidth="3"
      />

      {/* eyes */}
      <circle cx="80" cy="92" r="9" fill="#ffffff" />
      <circle cx="120" cy="92" r="9" fill="#ffffff" />
      <circle cx="82" cy="94" r="4.2" fill="#1b1830" />
      <circle cx="122" cy="94" r="4.2" fill="#1b1830" />

      {/* calm confident smile */}
      <path
        d="M82 118 q18 16 36 0"
        stroke="#ffffff"
        strokeWidth="5"
        strokeLinecap="round"
        fill="none"
      />

      {/* radical mark badge, top-right */}
      <g transform="translate(112 40)">
        <path
          d="M0 20 L8 20 L15 34 L26 4 L52 4"
          stroke="#ffffff"
          strokeWidth="5"
          strokeLinecap="round"
          strokeLinejoin="round"
          fill="none"
        />
      </g>
    </svg>
  );
}
