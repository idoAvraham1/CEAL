"use client";

import { useState } from "react";

type Key = { label: string; insert: string; title?: string };

const TABS: { id: string; label: string; keys: Key[] }[] = [
  {
    id: "basics",
    label: "Basics",
    keys: [
      { label: "+", insert: "+", title: "Plus" },
      { label: "−", insert: "−", title: "Minus" },
      { label: "×", insert: "×", title: "Times" },
      { label: "÷", insert: "÷", title: "Divide" },
      { label: "=", insert: "=", title: "Equals" },
      { label: "(", insert: "(", title: "Open (" },
      { label: ")", insert: ")", title: "Close )" },
      { label: "²", insert: "²", title: "Squared" },
      { label: "³", insert: "³", title: "Cubed" },
      { label: "√", insert: "√", title: "Square root" },
      { label: "π", insert: "π", title: "Pi" },
      { label: "°", insert: "°", title: "Degrees" },
      { label: "/", insert: "/", title: "Fraction slash" },
      { label: "<", insert: "<", title: "Less than" },
      { label: ">", insert: ">", title: "Greater than" },
      { label: "≤", insert: "≤", title: "Less or equal" },
      { label: "≥", insert: "≥", title: "Greater or equal" },
      { label: "≠", insert: "≠", title: "Not equal" },
      { label: "±", insert: "±", title: "Plus or minus" },
      { label: "½", insert: "½", title: "One half" },
      { label: "¼", insert: "¼", title: "One quarter" },
      { label: "¾", insert: "¾", title: "Three quarters" },
      { label: "%", insert: "%", title: "Percent" },
      { label: "…", insert: "…", title: "Dots" },
    ],
  },
  {
    id: "geo",
    label: "Shapes",
    keys: [
      { label: "△", insert: "△", title: "Triangle" },
      { label: "∠", insert: "∠", title: "Angle" },
      { label: "°", insert: "°", title: "Degrees" },
      { label: "⊥", insert: "⊥", title: "Perpendicular" },
      { label: "∥", insert: "∥", title: "Parallel" },
      { label: "≅", insert: "≅", title: "Congruent" },
      { label: "~", insert: "~", title: "Similar" },
      { label: "π", insert: "π", title: "Pi" },
      { label: "□", insert: "□", title: "Square / rectangle" },
      { label: "○", insert: "○", title: "Circle" },
    ],
  },
  {
    id: "letters",
    label: "Letters",
    keys: [
      { label: "x", insert: "x", title: "x" },
      { label: "y", insert: "y", title: "y" },
      { label: "z", insert: "z", title: "z" },
      { label: "a", insert: "a", title: "a" },
      { label: "b", insert: "b", title: "b" },
      { label: "c", insert: "c", title: "c" },
      { label: "n", insert: "n", title: "n" },
      { label: "r", insert: "r", title: "r (radius)" },
      { label: "A", insert: "A", title: "A (area)" },
      { label: "P", insert: "P", title: "P (perimeter)" },
    ],
  },
];

export function MathSymbolPad({
  onInsert,
  onClose,
  disabled,
}: {
  onInsert: (symbol: string) => void;
  onClose: () => void;
  disabled?: boolean;
}) {
  const [tab, setTab] = useState(0);
  const current = TABS[tab] ?? TABS[0];

  return (
    <div className="ceal-math-pad" role="group" aria-label="Math symbol keyboard">
      <div className="ceal-math-pad__bar">
        <div className="ceal-math-pad__tabs" role="tablist">
          {TABS.map((t, i) => (
            <button
              key={t.id}
              type="button"
              role="tab"
              aria-selected={i === tab}
              className={`ceal-math-pad__tab${i === tab ? " is-active" : ""}`}
              onClick={() => setTab(i)}
              disabled={disabled}
            >
              {t.label}
            </button>
          ))}
        </div>
        <button
          type="button"
          className="btn btn-quiet btn-sm ceal-math-pad__close"
          onClick={onClose}
          disabled={disabled}
        >
          Close
        </button>
      </div>

      <div className="ceal-math-pad__keys">
        {current.keys.map((k) => (
          <button
            key={`${current.id}-${k.label}`}
            type="button"
            className="ceal-math-pad__key"
            onMouseDown={(e) => {
              // Keep focus/caret in the textarea (don't steal focus).
              e.preventDefault();
            }}
            onClick={() => onInsert(k.insert)}
            disabled={disabled}
            title={k.title ?? k.label}
          >
            {k.label}
          </button>
        ))}
      </div>

      <div className="ceal-math-pad__nav">
        <button
          type="button"
          className="ceal-math-pad__nav-btn"
          aria-label="Previous symbol set"
          disabled={disabled || tab === 0}
          onMouseDown={(e) => e.preventDefault()}
          onClick={() => setTab((t) => Math.max(0, t - 1))}
        >
          ‹
        </button>
        <span className="ceal-math-pad__nav-label">
          {tab + 1} / {TABS.length}
        </span>
        <button
          type="button"
          className="ceal-math-pad__nav-btn"
          aria-label="Next symbol set"
          disabled={disabled || tab >= TABS.length - 1}
          onMouseDown={(e) => e.preventDefault()}
          onClick={() => setTab((t) => Math.min(TABS.length - 1, t + 1))}
        >
          ›
        </button>
      </div>
    </div>
  );
}
