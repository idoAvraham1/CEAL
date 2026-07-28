"use client";

import {
  forwardRef,
  useEffect,
  useImperativeHandle,
  useRef,
  useState,
} from "react";
import { IconCoach, IconMath, IconUpload } from "@/components/Icons";
import { MathSymbolPad } from "@/components/chat/MathSymbolPad";

export type ComposerPayload = {
  text: string;
  attempt: string | null;
  file: File | null;
};

/** Desk tiles prime the composer without sending. */
export type ComposerPrime = {
  coachMode: boolean;
  text?: string;
  attempt?: string;
  file?: File | null;
};

export type ComposerHandle = {
  prime: (payload: ComposerPrime) => void;
  /** Focus the main text box in chat mode (session follow-up). */
  focusChat: () => void;
};

/** Insert text at the caret (or replace selection), then restore focus. */
function insertAtCaret(
  el: HTMLTextAreaElement | HTMLInputElement,
  value: string,
  setValue: (next: string) => void,
  chunk: string,
) {
  const start = el.selectionStart ?? value.length;
  const end = el.selectionEnd ?? value.length;
  const next = value.slice(0, start) + chunk + value.slice(end);
  const caret = start + chunk.length;
  setValue(next);
  requestAnimationFrame(() => {
    el.focus();
    el.setSelectionRange(caret, caret);
  });
}

export const Composer = forwardRef<
  ComposerHandle,
  {
    busy: boolean;
    onSendChat: (text: string) => void;
    onSendCoach: (payload: ComposerPayload) => void;
  }
>(function Composer({ busy, onSendChat, onSendCoach }, ref) {
  const [coachMode, setCoachMode] = useState(false);
  const [keyboardOpen, setKeyboardOpen] = useState(false);
  const [text, setText] = useState("");
  const [attempt, setAttempt] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);
  const textRef = useRef<HTMLTextAreaElement>(null);
  const attemptRef = useRef<HTMLInputElement>(null);
  /** Last field the kid typed in — symbols go there. */
  const insertTargetRef = useRef<"text" | "attempt">("text");
  const previewRef = useRef<string | null>(null);

  useEffect(() => {
    previewRef.current = preview;
  }, [preview]);

  useEffect(() => {
    if (file) setCoachMode(true);
  }, [file]);

  useEffect(() => {
    return () => {
      if (previewRef.current) URL.revokeObjectURL(previewRef.current);
    };
  }, []);

  function clearAttachment() {
    setFile(null);
    if (preview) URL.revokeObjectURL(preview);
    setPreview(null);
    if (fileRef.current) fileRef.current.value = "";
  }

  function resetAfterSend() {
    setText("");
    setAttempt("");
    setKeyboardOpen(false);
    clearAttachment();
    setCoachMode(false);
    insertTargetRef.current = "text";
  }

  function onPick(f: File | null) {
    if (preview) URL.revokeObjectURL(preview);
    if (!f) {
      setFile(null);
      setPreview(null);
      return;
    }
    setFile(f);
    setPreview(URL.createObjectURL(f));
  }

  useImperativeHandle(ref, () => ({
    prime(payload: ComposerPrime) {
      setKeyboardOpen(false);
      setCoachMode(payload.coachMode);
      setText(payload.text ?? "");
      setAttempt(payload.attempt ?? "");

      if (payload.file !== undefined) {
        if (previewRef.current) {
          URL.revokeObjectURL(previewRef.current);
          previewRef.current = null;
        }
        if (payload.file) {
          const url = URL.createObjectURL(payload.file);
          previewRef.current = url;
          setFile(payload.file);
          setPreview(url);
        } else {
          setFile(null);
          setPreview(null);
          if (fileRef.current) fileRef.current.value = "";
        }
      }

      insertTargetRef.current = "text";
      requestAnimationFrame(() => {
        textRef.current?.focus();
        textRef.current?.scrollIntoView({
          block: "nearest",
          behavior: "smooth",
        });
      });
    },
    focusChat() {
      setCoachMode(false);
      setKeyboardOpen(false);
      insertTargetRef.current = "text";
      requestAnimationFrame(() => {
        textRef.current?.focus();
        textRef.current?.scrollIntoView({
          block: "nearest",
          behavior: "smooth",
        });
      });
    },
  }));

  function submit() {
    if (busy) return;
    const t = text.trim();
    const a = attempt.trim() || null;

    if (coachMode) {
      if (!t && !file) return;
      onSendCoach({ text: t, attempt: a, file });
      resetAfterSend();
      return;
    }

    if (!t) return;
    onSendChat(t);
    setText("");
    setKeyboardOpen(false);
  }

  function insertSymbol(symbol: string) {
    if (insertTargetRef.current === "attempt" && coachMode && attemptRef.current) {
      insertAtCaret(attemptRef.current, attempt, setAttempt, symbol);
      return;
    }
    if (textRef.current) {
      insertAtCaret(textRef.current, text, setText, symbol);
    }
  }

  const canSend = coachMode
    ? Boolean(text.trim()) || Boolean(file)
    : Boolean(text.trim());

  return (
    <div className="composer-bar p-2 sm:p-2.5">
      {coachMode && (
        <div className="mb-3 flex items-center justify-between gap-2">
          <span className="ceal-badge inline-flex items-center gap-1.5">
            <IconCoach size={12} />
            Coach mode
          </span>
          <button
            type="button"
            className="btn btn-quiet btn-sm"
            onClick={() => {
              setCoachMode(false);
              setAttempt("");
              clearAttachment();
              insertTargetRef.current = "text";
            }}
            disabled={busy}
          >
            Back to chat
          </button>
        </div>
      )}

      {preview && (
        <div className="mb-3 flex items-center gap-3 rounded-[var(--elev-2-radius)] bg-[var(--color-surface-sunken)] p-2">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={preview}
            alt="Attachment preview"
            className="h-14 w-14 rounded-lg object-cover"
          />
          <div className="min-w-0 flex-1 text-sm">
            <div className="truncate font-semibold">{file?.name}</div>
            <div className="text-xs text-[var(--color-muted)]">
              Printed worksheets work best. Add what you tried below.
            </div>
          </div>
          <button
            type="button"
            className="btn btn-quiet btn-sm"
            onClick={clearAttachment}
          >
            Remove
          </button>
        </div>
      )}

      <textarea
        ref={textRef}
        className="field min-h-[40px] max-h-[120px] resize-none border-0 bg-transparent shadow-none focus:shadow-none"
        placeholder={
          coachMode
            ? "Paste or type the math problem"
            : "Ask a question, or open the math keyboard for symbols"
        }
        value={text}
        onChange={(e) => setText(e.target.value)}
        onFocus={() => {
          insertTargetRef.current = "text";
        }}
        onKeyDown={(e) => {
          if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            submit();
          }
        }}
        disabled={busy}
      />

      {keyboardOpen && (
        <MathSymbolPad
          disabled={busy}
          onInsert={insertSymbol}
          onClose={() => setKeyboardOpen(false)}
        />
      )}

      {coachMode && (
        <input
          ref={attemptRef}
          className="field mt-2"
          placeholder="What did you try? (optional)"
          value={attempt}
          onChange={(e) => setAttempt(e.target.value)}
          onFocus={() => {
            insertTargetRef.current = "attempt";
          }}
          disabled={busy}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              e.preventDefault();
              submit();
            }
          }}
        />
      )}

      <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <input
            ref={fileRef}
            type="file"
            accept="image/*"
            className="hidden"
            onChange={(e) => onPick(e.target.files?.[0] ?? null)}
          />
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => fileRef.current?.click()}
            disabled={busy}
            title="Upload homework photo (opens Coach mode)"
          >
            <IconUpload size={15} />
            Attach photo
          </button>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            aria-pressed={coachMode}
            onClick={() => setCoachMode((v) => !v)}
            disabled={busy}
            title="Progressive hints session"
          >
            <IconCoach size={15} />
            Coach
          </button>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            aria-pressed={keyboardOpen}
            onClick={() => {
              setKeyboardOpen((v) => {
                const next = !v;
                if (next) {
                  requestAnimationFrame(() => textRef.current?.focus());
                }
                return next;
              });
            }}
            disabled={busy}
            title="Insert math symbols at the cursor, then keep typing"
          >
            <IconMath size={15} />
            {keyboardOpen ? "Hide math" : "Math keyboard"}
          </button>
        </div>
        <button
          type="button"
          className="btn btn-primary btn-sm"
          onClick={submit}
          disabled={busy || !canSend}
        >
          {busy ? "Working…" : coachMode ? "Coach this" : "Send"}
        </button>
      </div>
    </div>
  );
});
