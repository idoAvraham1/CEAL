"use client";

import { useEffect, useId, useState } from "react";

// "Rad": a slate tablet that studies alongside you. Peer at a desk, not a party mascot.

export type MascotPose =
  | "idle"
  | "think"
  | "cheer"
  | "nudge"
  | "wave"
  | "stuck"
  | "locked";

export function Mascot({
  size = 160,
  pose = "idle",
  className,
  animate = false,
}: {
  size?: number;
  pose?: MascotPose;
  className?: string;
  animate?: boolean;
}) {
  const gradId = useId().replace(/:/g, "");
  const bust = size < 40;
  const [blink, setBlink] = useState(false);
  const [cheerBounce, setCheerBounce] = useState(false);

  useEffect(() => {
    if (!animate || pose !== "idle") return;
    let timeout: number;
    const schedule = () => {
      const wait = 4000 + Math.random() * 3000;
      timeout = window.setTimeout(() => {
        setBlink(true);
        window.setTimeout(() => setBlink(false), 90);
        schedule();
      }, wait);
    };
    schedule();
    return () => window.clearTimeout(timeout);
  }, [animate, pose]);

  useEffect(() => {
    if (!animate || pose !== "cheer") return;
    setCheerBounce(true);
    const id = window.setTimeout(() => setCheerBounce(false), 420);
    return () => window.clearTimeout(id);
  }, [animate, pose]);

  const locked = pose === "locked";
  const bodyFrom = locked
    ? "var(--color-secondary-500)"
    : "var(--color-primary-500)";
  const bodyTo = locked
    ? "var(--color-secondary-700)"
    : "var(--color-primary-700)";

  const viewBox = bust ? "0 0 120 120" : "0 0 200 200";
  const transform = bust ? "translate(-40 -20)" : undefined;

  const rootStyle: React.CSSProperties = {
    transform:
      pose === "nudge"
        ? "rotate(-4deg)"
        : cheerBounce
          ? undefined
          : undefined,
  };

  return (
    <svg
      width={size}
      height={size}
      viewBox={viewBox}
      fill="none"
      className={`mascot-root ${className ?? ""} ${cheerBounce ? "mascot-cheer" : ""}`}
      style={rootStyle}
      role="img"
      aria-label="Rad, the CEAL study buddy"
    >
      <defs>
        <linearGradient id={`radBody-${gradId}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor={bodyFrom} />
          <stop offset="1" stopColor={bodyTo} />
        </linearGradient>
      </defs>

      <g transform={transform}>
        {!bust && (
          <ellipse
            cx="100"
            cy="186"
            rx="48"
            ry="8"
            fill="var(--color-primary-900)"
            opacity="0.1"
          />
        )}

        {!bust && <Limbs pose={pose} />}

        {/* Slate body with top-right chamfer */}
        <path
          d={BODY_PATH}
          fill={`url(#radBody-${gradId})`}
        />

        {/* Chamfer fold line */}
        <path
          d="M140 40 L154 54"
          stroke="#ffffff"
          strokeOpacity="0.3"
          strokeWidth="2"
          strokeLinecap="round"
        />

        {/* Bezel inset */}
        <path
          d={BEZEL_PATH}
          fill="none"
          stroke="var(--color-primary-900)"
          strokeOpacity="0.55"
          strokeWidth="2"
        />

        {/* Engraved radical, lower-left of face */}
        <g transform="translate(52 118)" opacity="0.22">
          <path
            d="M0 10 L6 10 L12 24 L20 2 L38 2"
            stroke="#ffffff"
            strokeWidth="3"
            strokeLinecap="round"
            strokeLinejoin="round"
            fill="none"
          />
        </g>

        <Face pose={pose} blink={blink && animate && pose === "idle"} />

        {pose === "think" && !bust && (
          <g opacity="0.85">
            <circle cx="156" cy="48" r="4" fill="var(--color-primary-500)" />
            <circle cx="168" cy="36" r="3" fill="var(--color-primary-500)" />
            <circle cx="176" cy="24" r="2.2" fill="var(--color-primary-500)" />
          </g>
        )}

        {pose === "cheer" && !bust && (
          <g stroke="var(--color-secondary-500)" strokeWidth="2.5" strokeLinecap="round">
            <path d="M34 52 L28 42" />
            <path d="M166 52 L172 42" />
            <path d="M100 28 L100 18" />
          </g>
        )}

        {pose === "locked" && !bust && (
          <g transform="translate(158 108)">
            <circle cx="0" cy="0" r="5" fill="var(--color-secondary-100)" stroke="var(--color-secondary-700)" strokeWidth="1.5" />
            <rect x="-1.5" y="4" width="3" height="10" rx="1" fill="var(--color-secondary-700)" />
            <circle cx="0" cy="0" r="1.6" fill="var(--color-secondary-700)" />
          </g>
        )}
      </g>

      <style>{`
        @media (prefers-reduced-motion: no-preference) {
          .mascot-cheer {
            animation: mascot-bounce 420ms cubic-bezier(0.22, 1, 0.36, 1) both;
          }
          @keyframes mascot-bounce {
            0% { transform: translateY(0); }
            40% { transform: translateY(-6px); }
            100% { transform: translateY(0); }
          }
        }
      `}</style>
    </svg>
  );
}

/** Body: TL/BL/BR radius 26, TR 22-unit 45° chamfer. */
const BODY_PATH =
  "M66 36 L138 36 L160 58 L160 130 Q160 156 134 156 L66 156 Q40 156 40 130 L40 62 Q40 36 66 36 Z";

/** Bezel inset ~7 units from body edge. */
const BEZEL_PATH =
  "M70 45 L135 45 L151 61 L151 126 Q151 145 132 145 L70 145 Q49 145 49 126 L49 64 Q49 45 70 45 Z";

function Limbs({ pose }: { pose: MascotPose }) {
  const ink = "var(--color-primary-900)";

  if (pose === "wave") {
    return (
      <>
        <path d="M52 98 L28 70" stroke={ink} strokeWidth="5" strokeLinecap="round" />
        <circle cx="28" cy="70" r="6" fill={ink} />
        <path d="M148 98 L170 62" stroke={ink} strokeWidth="5" strokeLinecap="round" />
        <circle cx="170" cy="62" r="6" fill={ink} />
        <path d="M78 160 L70 186" stroke={ink} strokeWidth="5" strokeLinecap="round" />
        <ellipse cx="70" cy="188" rx="9" ry="5.5" fill={ink} />
        <path d="M122 160 L130 186" stroke={ink} strokeWidth="5" strokeLinecap="round" />
        <ellipse cx="130" cy="188" rx="9" ry="5.5" fill={ink} />
      </>
    );
  }

  if (pose === "cheer") {
    return (
      <>
        <path d="M52 98 L34 52" stroke={ink} strokeWidth="5" strokeLinecap="round" />
        <circle cx="34" cy="52" r="6" fill={ink} />
        <path d="M148 98 L166 52" stroke={ink} strokeWidth="5" strokeLinecap="round" />
        <circle cx="166" cy="52" r="6" fill={ink} />
        <path d="M78 160 L70 186" stroke={ink} strokeWidth="5" strokeLinecap="round" />
        <ellipse cx="70" cy="188" rx="9" ry="5.5" fill={ink} />
        <path d="M122 160 L130 186" stroke={ink} strokeWidth="5" strokeLinecap="round" />
        <ellipse cx="130" cy="188" rx="9" ry="5.5" fill={ink} />
      </>
    );
  }

  if (pose === "think") {
    return (
      <>
        <path d="M52 110 L40 130" stroke={ink} strokeWidth="5" strokeLinecap="round" />
        <circle cx="40" cy="130" r="6" fill={ink} />
        <path d="M148 98 L162 78" stroke={ink} strokeWidth="5" strokeLinecap="round" />
        <circle cx="162" cy="78" r="6" fill={ink} />
        <path d="M78 160 L70 186" stroke={ink} strokeWidth="5" strokeLinecap="round" />
        <ellipse cx="70" cy="188" rx="9" ry="5.5" fill={ink} />
        <path d="M122 160 L130 186" stroke={ink} strokeWidth="5" strokeLinecap="round" />
        <ellipse cx="130" cy="188" rx="9" ry="5.5" fill={ink} />
      </>
    );
  }

  if (pose === "nudge") {
    return (
      <>
        <path d="M52 105 L36 125" stroke={ink} strokeWidth="5" strokeLinecap="round" />
        <circle cx="36" cy="125" r="6" fill={ink} />
        <path d="M148 105 L176 140" stroke={ink} strokeWidth="5" strokeLinecap="round" />
        <circle cx="176" cy="140" r="6" fill={ink} />
        <path d="M78 160 L70 186" stroke={ink} strokeWidth="5" strokeLinecap="round" />
        <ellipse cx="70" cy="188" rx="9" ry="5.5" fill={ink} />
        <path d="M122 160 L130 186" stroke={ink} strokeWidth="5" strokeLinecap="round" />
        <ellipse cx="130" cy="188" rx="9" ry="5.5" fill={ink} />
      </>
    );
  }

  if (pose === "stuck") {
    return (
      <>
        <path d="M52 98 L34 70" stroke={ink} strokeWidth="5" strokeLinecap="round" />
        <circle cx="34" cy="70" r="6" fill={ink} />
        <path d="M148 105 L162 130" stroke={ink} strokeWidth="5" strokeLinecap="round" />
        <circle cx="162" cy="130" r="6" fill={ink} />
        <path d="M78 160 L70 186" stroke={ink} strokeWidth="5" strokeLinecap="round" />
        <ellipse cx="70" cy="188" rx="9" ry="5.5" fill={ink} />
        <path d="M122 160 L130 186" stroke={ink} strokeWidth="5" strokeLinecap="round" />
        <ellipse cx="130" cy="188" rx="9" ry="5.5" fill={ink} />
      </>
    );
  }

  if (pose === "locked") {
    return (
      <>
        <path d="M52 105 L38 130" stroke={ink} strokeWidth="5" strokeLinecap="round" />
        <circle cx="38" cy="130" r="6" fill={ink} />
        <path d="M148 105 L158 112" stroke={ink} strokeWidth="5" strokeLinecap="round" />
        <circle cx="158" cy="112" r="6" fill={ink} />
        <path d="M78 160 L70 186" stroke={ink} strokeWidth="5" strokeLinecap="round" />
        <ellipse cx="70" cy="188" rx="9" ry="5.5" fill={ink} />
        <path d="M122 160 L130 186" stroke={ink} strokeWidth="5" strokeLinecap="round" />
        <ellipse cx="130" cy="188" rx="9" ry="5.5" fill={ink} />
      </>
    );
  }

  // idle
  return (
    <>
      <path d="M52 105 L38 130" stroke={ink} strokeWidth="5" strokeLinecap="round" />
      <circle cx="38" cy="130" r="6" fill={ink} />
      <path d="M148 105 L162 130" stroke={ink} strokeWidth="5" strokeLinecap="round" />
      <circle cx="162" cy="130" r="6" fill={ink} />
      <path d="M78 160 L70 186" stroke={ink} strokeWidth="5" strokeLinecap="round" />
      <ellipse cx="70" cy="188" rx="9" ry="5.5" fill={ink} />
      <path d="M122 160 L130 186" stroke={ink} strokeWidth="5" strokeLinecap="round" />
      <ellipse cx="130" cy="188" rx="9" ry="5.5" fill={ink} />
    </>
  );
}

function Face({ pose, blink }: { pose: MascotPose; blink: boolean }) {
  const ink = "var(--color-primary-900)";
  const eyeScale = blink ? "scaleY(0.1)" : "scaleY(1)";

  const leftCy = 92;
  const rightCy = 93;
  let leftPupil = { x: 82, y: leftCy + 2 };
  let rightPupil = { x: 118, y: rightCy + 2 };

  if (pose === "think") {
    leftPupil = { x: 80, y: leftCy };
    rightPupil = { x: 116, y: rightCy };
  } else if (pose === "wave") {
    leftPupil = { x: 82, y: leftCy + 1 };
    rightPupil = { x: 118, y: rightCy + 1 };
  } else if (pose === "stuck") {
    leftPupil = { x: 84, y: leftCy + 3 };
    rightPupil = { x: 120, y: rightCy + 3 };
  } else if (pose === "nudge") {
    leftPupil = { x: 83, y: leftCy + 2 };
    rightPupil = { x: 119, y: rightCy + 2 };
  }

  const brow =
    pose === "think" ? (
      <path
        d="M70 78 q10 -8 20 0"
        stroke={ink}
        strokeWidth="3"
        strokeLinecap="round"
        fill="none"
      />
    ) : pose === "nudge" ? (
      <path
        d="M108 80 q10 6 20 0"
        stroke={ink}
        strokeWidth="3"
        strokeLinecap="round"
        fill="none"
      />
    ) : null;

  let mouth: React.ReactNode;
  if (pose === "cheer") {
    mouth = (
      <path
        d="M86 110 q14 16 28 0"
        stroke="#fff"
        strokeWidth="4"
        strokeLinecap="round"
        fill="rgba(255,255,255,0.25)"
      />
    );
  } else if (pose === "think" || pose === "locked") {
    mouth = (
      <path
        d="M90 122 h20"
        stroke="#fff"
        strokeWidth="4.5"
        strokeLinecap="round"
        fill="none"
      />
    );
  } else if (pose === "stuck") {
    mouth = (
      <path
        d="M88 122 L112 124"
        stroke="#fff"
        strokeWidth="4.5"
        strokeLinecap="round"
        fill="none"
      />
    );
  } else if (pose === "nudge") {
    mouth = (
      <path
        d="M86 120 q18 6 28 -2"
        stroke="#fff"
        strokeWidth="4.5"
        strokeLinecap="round"
        fill="none"
      />
    );
  } else if (pose === "wave") {
    mouth = (
      <path
        d="M82 116 q18 14 36 0"
        stroke="#fff"
        strokeWidth="5"
        strokeLinecap="round"
        fill="none"
      />
    );
  } else {
    mouth = (
      <path
        d="M86 120 q14 8 28 0"
        stroke="#fff"
        strokeWidth="4"
        strokeLinecap="round"
        fill="none"
        opacity="0.85"
      />
    );
  }

  const cheerEyes = pose === "cheer";

  return (
    <>
      {cheerEyes ? (
        <>
          <path
            d="M74 94 q8 -10 16 0"
            stroke="#fff"
            strokeWidth="3"
            strokeLinecap="round"
            fill="none"
          />
          <path
            d="M110 95 q8 -10 16 0"
            stroke="#fff"
            strokeWidth="3"
            strokeLinecap="round"
            fill="none"
          />
        </>
      ) : (
        <>
          <g style={{ transform: eyeScale, transformOrigin: `82px ${leftCy}px` }}>
            <circle cx="82" cy={leftCy} r="8.5" fill="#ffffff" />
            <circle cx={leftPupil.x} cy={leftPupil.y} r="3.8" fill={ink} />
          </g>
          <g style={{ transform: eyeScale, transformOrigin: `118px ${rightCy}px` }}>
            <circle cx="118" cy={rightCy} r="7.5" fill="#ffffff" />
            <circle cx={rightPupil.x} cy={rightPupil.y} r="3.4" fill={ink} />
          </g>
        </>
      )}
      {brow}
      {mouth}
    </>
  );
}
