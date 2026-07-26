"use client";

import { useMemo } from "react";
import katex from "katex";

export type Fragment =
  | { type: "text"; value: string }
  | { type: "math"; latex: string; original: string };

/**
 * Tokenise mixed plain + math text. Never mutates the raw string before
 * classification; Unicode is converted to LaTeX only inside math fragments.
 */
export function toFragments(raw: string): Fragment[] {
  const text = raw || "";
  if (!text) return [{ type: "text", value: "" }];

  // One alternation over the original text. Order matters: specific atoms first.
  const re =
    /\$([^$]+)\$|(\d+(?:\.\d+)?)°|(\d+(?:\.\d+)?)%|(∠)([A-Za-z]+)|([△Δ])([A-Za-z]+)|(√)(\d+(?:\.\d+)?)|(\d+)\/(\d+)|((?:[A-Za-z]\d*|\d+(?:\.\d+)?)(?:\s*[+\-×÷=*/]\s*(?:[A-Za-z]\d*|\d+(?:\.\d+)?))+(?:\s*=\s*(?:[A-Za-z]\d*|\d+(?:\.\d+)?))?|[A-Za-z]\d*\s*=\s*\d+(?:\.\d+)?)/g;

  const parts: Fragment[] = [];
  let last = 0;
  let m: RegExpExecArray | null;

  while ((m = re.exec(text))) {
    if (m.index > last) {
      parts.push({ type: "text", value: text.slice(last, m.index) });
    }

    const original = m[0];

    // Dollar span: only math if contents look like LaTeX.
    if (m[1] !== undefined) {
      const inner = m[1];
      if (/[\\^_]/.test(inner)) {
        parts.push({ type: "math", latex: inner.trim(), original });
      } else {
        parts.push({ type: "text", value: original });
      }
      last = m.index + original.length;
      continue;
    }

    let latex: string | null = null;

    if (m[2] !== undefined) {
      // number + degree
      latex = `${m[2]}^{\\circ}`;
    } else if (m[3] !== undefined) {
      // number + percent
      latex = `${m[3]}\\%`;
    } else if (m[4] !== undefined) {
      // ∠ABC
      latex = `\\angle ${m[5]}`;
    } else if (m[6] !== undefined) {
      // △ABC or ΔABC
      latex = `\\triangle ${m[7]}`;
    } else if (m[8] !== undefined) {
      // √144
      latex = `\\sqrt{${m[9]}}`;
    } else if (m[10] !== undefined) {
      // 3/4 numeric fraction
      latex = `\\frac{${m[10]}}{${m[11]}}`;
    } else if (m[12] !== undefined) {
      // operator chain or simple assignment
      latex = m[12]
        .replace(/×/g, "\\times ")
        .replace(/÷/g, "\\div ")
        .replace(/\*/g, "\\times ")
        .trim();
    }

    if (latex !== null) {
      parts.push({ type: "math", latex, original });
    } else {
      parts.push({ type: "text", value: original });
    }

    last = m.index + original.length;
  }

  if (last < text.length) {
    parts.push({ type: "text", value: text.slice(last) });
  }

  return parts.length ? parts : [{ type: "text", value: text }];
}

/** @deprecated Use toFragments. Kept name for any external callers. */
export function toLatexFragments(raw: string): Fragment[] {
  return toFragments(raw);
}

/**
 * KaTeX italicizes multi-letter identifiers. Models often write
 * `$Length \times Width = Area$` — wrap English words in `\text{…}` so
 * mid-sentence labels stay upright. Leave single-letter vars (x, y) alone.
 */
export function humanizeLatex(latex: string): string {
  const holes: string[] = [];
  const stash = (m: string) => {
    holes.push(m);
    return `\u0000${holes.length - 1}\u0000`;
  };

  let s = latex
    // Keep existing text-mode / styled groups intact.
    .replace(
      /\\(text|mathrm|mathbf|mathit|textbf|textrm|operatorname)\*?\{[^{}]*\}/g,
      stash,
    )
    // Stash control words (\times, \frac, \sqrt, …) so we don't wrap them.
    .replace(/\\[a-zA-Z]+\*?/g, stash);

  // 2+ Latin letters → upright text (Length, Width, Area, Perimeter, cm, …).
  s = s.replace(/[A-Za-z]{2,}/g, (word) => `\\text{${word}}`);

  return s.replace(/\u0000(\d+)\u0000/g, (_, i: string) => holes[Number(i)] ?? "");
}

function renderMath(latex: string, original: string): string {
  try {
    const prepared = humanizeLatex(latex);
    const html = katex.renderToString(prepared, {
      throwOnError: false,
      strict: "ignore",
      displayMode: false,
    });
    // KaTeX with throwOnError:false can still emit error spans for bad input.
    // If the rendered HTML exposes a backslash command as visible text, fall back.
    if (html.includes("katex-error")) {
      return escapeHtml(original);
    }
    return html;
  } catch {
    return escapeHtml(original);
  }
}

export function MathText({
  text,
  className = "",
}: {
  text: string;
  className?: string;
}) {
  const html = useMemo(() => {
    const parts = toFragments(text);
    return parts
      .map((p) => {
        if (p.type === "text") {
          return escapeHtml(p.value);
        }
        return `<span class="math-inline">${renderMath(p.latex, p.original)}</span>`;
      })
      .join("");
  }, [text]);

  return (
    <span className={className} dangerouslySetInnerHTML={{ __html: html }} />
  );
}

function escapeHtml(s: string): string {
  return s
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}
