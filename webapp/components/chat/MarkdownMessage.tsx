"use client";

import { useMemo } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";

/**
 * True when a delimited span is likely real TeX, not prose the model
 * accidentally wrapped (or left unclosed) inside $...$ / $$...$$.
 */
export function looksLikeMath(tex: string): boolean {
  const t = tex.trim();
  if (!t || t.length > 500) return false;
  // Multiple sentences → almost certainly prose swallowed by a bad delimiter.
  if (/[.!?]["')\]]*\s+[A-Z(]/.test(t)) return false;
  if ((t.match(/\n/g) || []).length > 4) return false;
  // Need at least one math-ish signal.
  return /[\\^_{}=]|\\[a-zA-Z]+|[+\-*/×÷]|≤|≥|≠|\d/.test(t);
}

/**
 * CommonMark strips the backslash from `\(` / `\[` before remark-math runs.
 * Also: models often leave unclosed $$ or wrap English in $...$ — that makes
 * KaTeX paint huge red error spans. Keep only balanced, math-looking spans.
 */
export function normalizeMathDelimiters(md: string): string {
  if (!md) return md;

  // Protect fenced / inline code so we don't touch `$` inside them.
  const holes: string[] = [];
  let s = md.replace(/```[\s\S]*?```|`[^`\n]+`/g, (m) => {
    holes.push(m);
    return `\0${holes.length - 1}\0`;
  });

  s = s
    .replace(/\\\[([\s\S]*?)\\\]/g, (_, tex: string) => {
      const t = tex.trim();
      return looksLikeMath(t) ? `$$${t}$$` : t;
    })
    .replace(/\\\(([\s\S]*?)\\\)/g, (_, tex: string) => {
      const t = tex.trim();
      return looksLikeMath(t) ? `$${t}$` : t;
    });

  s = rewriteDollarMath(s);

  return s.replace(/\0(\d+)\0/g, (_, i: string) => holes[Number(i)] ?? "");
}

function rewriteDollarMath(src: string): string {
  let out = "";
  let i = 0;

  while (i < src.length) {
    // Display $$...$$
    if (src.startsWith("$$", i)) {
      const end = src.indexOf("$$", i + 2);
      if (end === -1) {
        // Unclosed display: try to salvage a single-line formula, else drop $$.
        const rest = src.slice(i + 2);
        const nl = rest.search(/\r?\n/);
        if (nl > 0) {
          const head = rest.slice(0, nl).trim();
          const tail = rest.slice(nl);
          if (looksLikeMath(head) && !/[.!?]\s/.test(head)) {
            out += `$$${head}$$`;
            out += tail;
            break;
          }
        }
        out += rest;
        break;
      }
      const inner = src.slice(i + 2, end);
      const t = inner.trim();
      if (looksLikeMath(t)) out += `$$${t}$$`;
      else out += inner;
      i = end + 2;
      continue;
    }

    // Inline $...$ (not part of $$)
    if (src[i] === "$") {
      let j = i + 1;
      while (j < src.length) {
        if (src[j] === "$" && src[j - 1] !== "\\") break;
        // Inline math should not span blank lines.
        if (src[j] === "\n" && src[j + 1] === "\n") {
          j = -1;
          break;
        }
        j++;
      }
      if (j < 0 || j >= src.length) {
        // Lone / unclosed $ — keep as a literal dollar.
        out += "$";
        i += 1;
        continue;
      }

      const inner = src.slice(i + 1, j);
      const t = inner.trim();
      // Model closed with $$ after opening $ → treat as display.
      const closedWithDisplay = src[j + 1] === "$";
      if (t && looksLikeMath(t) && (closedWithDisplay || !t.includes("\n"))) {
        out += closedWithDisplay ? `$$${t}$$` : `$${t}$`;
        i = j + (closedWithDisplay ? 2 : 1);
      } else {
        out += inner;
        i = j + (closedWithDisplay ? 2 : 1);
      }
      continue;
    }

    out += src[i];
    i += 1;
  }

  return out;
}

const KATEX_OPTS = {
  throwOnError: false,
  strict: "ignore" as const,
  // Soft fallback color if something still fails after sanitizing.
  errorColor: "var(--color-muted)",
};

export function MarkdownMessage({ text }: { text: string }) {
  const source = useMemo(() => normalizeMathDelimiters(text), [text]);

  return (
    <div className="chat-md">
      <ReactMarkdown
        remarkPlugins={[remarkGfm, remarkMath]}
        rehypePlugins={[[rehypeKatex, KATEX_OPTS]]}
      >
        {source}
      </ReactMarkdown>
    </div>
  );
}
