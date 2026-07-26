"use client";

import { useState } from "react";
import type { ConversationSummary } from "@/lib/conversations";

interface HistorySidebarProps {
  conversations: ConversationSummary[];
  activeId: string | null;
  loading: boolean;
  mobileOpen: boolean;
  onClose: () => void;
  onNewChat: () => void;
  onSelect: (id: string) => void;
  onRename: (id: string, title: string) => void;
  onDelete: (id: string) => void;
}

function relativeTime(iso: string): string {
  const then = new Date(iso).getTime();
  if (Number.isNaN(then)) return "";
  const diff = Date.now() - then;
  const min = Math.round(diff / 60000);
  if (min < 1) return "just now";
  if (min < 60) return `${min}m ago`;
  const hr = Math.round(min / 60);
  if (hr < 24) return `${hr}h ago`;
  const day = Math.round(hr / 24);
  if (day < 7) return `${day}d ago`;
  return new Date(iso).toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
  });
}

export function HistorySidebar(props: HistorySidebarProps) {
  return (
    <>
      <aside className="hidden w-52 shrink-0 flex-col border-r border-[var(--color-line)]/80 bg-[rgba(242,244,243,0.85)] lg:w-56 md:flex">
        <PanelBody {...props} />
      </aside>

      {props.mobileOpen && (
        <div className="fixed inset-0 z-40 md:hidden">
          <div
            className="absolute inset-0 bg-black/30 backdrop-blur-[1px]"
            onClick={props.onClose}
          />
          <aside className="absolute left-0 top-0 flex h-full w-64 flex-col border-r border-[var(--color-line)]/80 bg-[var(--color-paper)] shadow-xl">
            <PanelBody {...props} />
          </aside>
        </div>
      )}
    </>
  );
}

function PanelBody({
  conversations,
  activeId,
  loading,
  onNewChat,
  onSelect,
  onRename,
  onDelete,
}: HistorySidebarProps) {
  const [editingId, setEditingId] = useState<string | null>(null);
  const [draft, setDraft] = useState("");

  function beginRename(c: ConversationSummary) {
    setEditingId(c.id);
    setDraft(c.title);
  }

  function commitRename(id: string) {
    const next = draft.trim();
    if (next) onRename(id, next);
    setEditingId(null);
    setDraft("");
  }

  return (
    <div className="flex h-full flex-col">
      <div className="shrink-0 p-2">
        <button
          className="btn btn-primary btn-sm w-full"
          onClick={onNewChat}
        >
          <span className="text-base leading-none">+</span> New chat
        </button>
      </div>

      <div className="flex-1 overflow-y-auto px-1.5 pb-2">
        {loading ? (
          <div className="px-3 py-6 text-sm text-[var(--color-muted)]">
            Loading…
          </div>
        ) : conversations.length === 0 ? (
          <div className="px-3 py-6 text-sm text-[var(--color-muted)]">
            No past chats yet. Ask a question or start a coaching session and it
            will show up here.
          </div>
        ) : (
          <ul className="flex flex-col gap-0.5">
            {conversations.map((c) => {
              const active = c.id === activeId;
              const editing = c.id === editingId;
              return (
                <li key={c.id} className="group relative">
                  {editing ? (
                    <input
                      autoFocus
                      className="field w-full text-sm"
                      value={draft}
                      onChange={(e) => setDraft(e.target.value)}
                      onBlur={() => commitRename(c.id)}
                      onKeyDown={(e) => {
                        if (e.key === "Enter") commitRename(c.id);
                        if (e.key === "Escape") {
                          setEditingId(null);
                          setDraft("");
                        }
                      }}
                    />
                  ) : (
                    <button
                      className={`flex w-full flex-col items-start gap-0.5 rounded-lg px-2.5 py-2 pr-14 text-left transition hover:bg-white/70 ${
                        active ? "bg-white shadow-sm" : ""
                      }`}
                      onClick={() => onSelect(c.id)}
                    >
                      <span className="line-clamp-1 w-full text-sm font-semibold text-[var(--color-ink)]">
                        {c.title}
                      </span>
                      <span className="flex items-center gap-1.5 text-[11px] text-[var(--color-muted)]">
                        <span className="uppercase tracking-wide">{c.kind}</span>
                        <span aria-hidden>·</span>
                        <span>{relativeTime(c.updated_at)}</span>
                      </span>
                    </button>
                  )}

                  {!editing && (
                    <div className="absolute right-2 top-1/2 flex -translate-y-1/2 items-center gap-1 opacity-0 transition group-hover:opacity-100 focus-within:opacity-100">
                      <button
                        aria-label="Rename chat"
                        title="Rename"
                        className="rounded-md p-1 text-[var(--color-muted)] hover:bg-[var(--color-line)]/40 hover:text-[var(--color-ink)]"
                        onClick={(e) => {
                          e.stopPropagation();
                          beginRename(c);
                        }}
                      >
                        <PencilIcon />
                      </button>
                      <button
                        aria-label="Delete chat"
                        title="Delete"
                        className="rounded-md p-1 text-[var(--color-muted)] hover:bg-[var(--color-warn)]/15 hover:text-[var(--color-warn)]"
                        onClick={(e) => {
                          e.stopPropagation();
                          if (
                            window.confirm(`Delete "${c.title}"? This can't be undone.`)
                          ) {
                            onDelete(c.id);
                          }
                        }}
                      >
                        <TrashIcon />
                      </button>
                    </div>
                  )}
                </li>
              );
            })}
          </ul>
        )}
      </div>
    </div>
  );
}

function PencilIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" aria-hidden>
      <path
        d="M4 20h4L18.5 9.5a2.121 2.121 0 0 0-3-3L5 17v3z"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

function TrashIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" aria-hidden>
      <path
        d="M4 7h16M9 7V5a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2m2 0v12a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V7"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}
