/** Small custom icon set for CEAL: scannable hierarchy without emoji. */

type IconProps = {
  size?: number;
  className?: string;
  title?: string;
};

function base({ size = 18, className, title, children }: IconProps & { children: React.ReactNode }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      className={className}
      role={title ? "img" : "presentation"}
      aria-label={title}
      aria-hidden={title ? undefined : true}
    >
      {children}
    </svg>
  );
}

export function IconHint(props: IconProps) {
  return base({
    ...props,
    children: (
      <>
        <path
          d="M12 3a6 6 0 0 0-3.5 10.8c.7.5 1.1 1.1 1.2 1.9h4.6c.1-.8.5-1.4 1.2-1.9A6 6 0 0 0 12 3Z"
          fill="var(--color-primary-100)"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinejoin="round"
        />
        <path
          d="M9 18h6M10 21h4"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
        />
        {/* Chalk ticks at 8, 12, and 4 o'clock */}
        <path
          d="M5.5 9.5 L3.8 8.2M12 2.2 V0.6M18.5 9.5 L20.2 8.2"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
        />
      </>
    ),
  });
}

export function IconLock(props: IconProps) {
  return base({
    ...props,
    children: (
      <>
        <rect
          x="5"
          y="11"
          width="14"
          height="10"
          rx="2"
          stroke="currentColor"
          strokeWidth="1.8"
        />
        <path
          d="M8 11V8a4 4 0 0 1 8 0v3"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
        />
        {/* Question-mark keyhole: not yet earned */}
        <path
          d="M12 14.2c0-.9.7-1.4 1.4-1.4.7 0 1.3.5 1.3 1.2 0 .7-.6 1-1.2 1.4-.4.25-.5.45-.5.85"
          stroke="currentColor"
          strokeWidth="1.6"
          strokeLinecap="round"
          fill="none"
        />
        <circle cx="12" cy="18.2" r="0.9" fill="currentColor" />
      </>
    ),
  });
}

export function IconUnlock(props: IconProps) {
  return base({
    ...props,
    children: (
      <>
        <rect
          x="5"
          y="11"
          width="14"
          height="10"
          rx="2"
          stroke="currentColor"
          strokeWidth="1.8"
        />
        <path
          d="M8 11V8a4 4 0 0 1 7.5-1.8"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
        />
      </>
    ),
  });
}

export function IconUpload(props: IconProps) {
  return base({
    ...props,
    children: (
      <>
        {/* Stack of pages */}
        <path
          d="M6 9h10a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-8a2 2 0 0 1 2-2Z"
          stroke="currentColor"
          strokeWidth="1.8"
          fill="none"
        />
        <path
          d="M8 7h10a2 2 0 0 1 2 2"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
        />
        {/* Lifted page corner */}
        <path
          d="M14 3h4l3 3v7a2 2 0 0 1-2 2h-5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2Z"
          fill="var(--color-primary-100)"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinejoin="round"
        />
        <path
          d="M18 3v3h3"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinejoin="round"
        />
      </>
    ),
  });
}

export function IconTwin(props: IconProps) {
  return base({
    ...props,
    children: (
      <>
        <rect
          x="2"
          y="5"
          width="10"
          height="14"
          rx="2"
          stroke="currentColor"
          strokeWidth="1.8"
        />
        <rect
          x="12"
          y="5"
          width="10"
          height="14"
          rx="2"
          stroke="currentColor"
          strokeWidth="1.8"
          fill="var(--color-primary-100)"
        />
      </>
    ),
  });
}

export function IconStreak(props: IconProps) {
  return base({
    ...props,
    children: (
      <path
        d="M13 2 6 13h5l-1 9 8-12h-5l0-8Z"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinejoin="round"
        fill="none"
      />
    ),
  });
}

export function IconCheck(props: IconProps) {
  return base({
    ...props,
    children: (
      <path
        d="M5 12.5 10 17.5 19 7"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    ),
  });
}

export function IconCoach(props: IconProps) {
  return base({
    ...props,
    children: (
      <>
        <path
          d="M3 10 L12 5 L21 10 L12 15 Z"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinejoin="round"
          fill="var(--color-primary-100)"
        />
        <path
          d="M7 12v4.5c0 1.2 2.2 2.2 5 2.2s5-1 5-2.2V12"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
        />
        <path
          d="M21 10v5"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
        />
      </>
    ),
  });
}

export function IconChat(props: IconProps) {
  return base({
    ...props,
    children: (
      <path
        d="M5 6.5A2.5 2.5 0 0 1 7.5 4h9A2.5 2.5 0 0 1 19 6.5v6A2.5 2.5 0 0 1 16.5 15H11l-3.8 3.2c-.5.4-1.2 0-1.2-.7V15A2.5 2.5 0 0 1 5 12.5v-6Z"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinejoin="round"
      />
    ),
  });
}

export function IconPin(props: IconProps) {
  return base({
    ...props,
    children: (
      <>
        <rect
          x="4"
          y="10"
          width="16"
          height="11"
          rx="2"
          stroke="currentColor"
          strokeWidth="1.8"
        />
        <circle cx="12" cy="15.5" r="1.6" fill="currentColor" />
        <path
          d="M8 10V7.5a4 4 0 0 1 8 0V10"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
        />
      </>
    ),
  });
}

export function IconWorksheet(props: IconProps) {
  return base({
    ...props,
    children: (
      <>
        {/* Page with folded top-right corner */}
        <path
          d="M5 5a2 2 0 0 1 2-2h8l4 4v12a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V5Z"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinejoin="round"
          fill="none"
        />
        <path
          d="M15 3v4h4"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinejoin="round"
        />
        <path
          d="M8 10h8"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
        />
        {/* One ruled line filled as a workbook highlight */}
        <rect
          x="8"
          y="13.1"
          width="8"
          height="1.8"
          rx="0.9"
          fill="var(--color-primary-100)"
        />
        <path
          d="M8 18h5"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
        />
      </>
    ),
  });
}

export function IconMath(props: IconProps) {
  return base({
    ...props,
    children: (
      <>
        <path
          d="M7 8h4M9 8v8"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
        />
        <path
          d="M14 9.5 17 14.5 20 9.5"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
          strokeLinejoin="round"
          fill="none"
        />
        <path
          d="M6 16.5h5"
          stroke="var(--color-primary-500, currentColor)"
          strokeWidth="1.8"
          strokeLinecap="round"
        />
      </>
    ),
  });
}
