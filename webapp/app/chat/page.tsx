"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useAuth } from "@/lib/auth";
import { gradeBand } from "@/lib/theme";
import { requestChat, requestCoaching } from "@/lib/api";
import { isRefusal, type SessionResponse } from "@/lib/types";
import { RequireAuth } from "@/components/RequireAuth";
import { AccountMenu } from "@/components/AccountMenu";
import { MobileMenuButton, SiteHeader } from "@/components/SiteHeader";
import {
  Composer,
  type ComposerHandle,
  type ComposerPayload,
} from "@/components/chat/Composer";
import { MessageList } from "@/components/chat/MessageList";
import { ChatEmptyState } from "@/components/chat/ChatEmptyState";
import { CoachStatus } from "@/components/chat/CoachStatus";
import { newId, type ThreadMessage } from "@/components/chat/types";
import { HistorySidebar } from "@/components/chat/HistorySidebar";
import {
  createConversation,
  deleteConversation,
  listConversations,
  loadConversation,
  renameConversation,
  saveThread,
  type ConversationKind,
  type ConversationSummary,
} from "@/lib/conversations";

export default function ChatPage() {
  return (
    <RequireAuth>
      <ChatPanel />
    </RequireAuth>
  );
}

function deriveMeta(messages: ThreadMessage[]): {
  title: string;
  kind: ConversationKind;
} {
  const sessionMsg = messages.find((m) => m.kind === "session");
  const isCoach = messages.some(
    (m) => m.kind === "session" || m.kind === "refusal",
  );
  let title = "New chat";
  if (sessionMsg && sessionMsg.kind === "session" && sessionMsg.session.skill) {
    title = sessionMsg.session.skill;
  } else {
    const firstUser = messages.find((m) => m.kind === "user");
    if (firstUser && firstUser.kind === "user") {
      const t = firstUser.text?.trim();
      if (t) title = t.length > 40 ? `${t.slice(0, 40)}…` : t;
      else if (firstUser.imageUrl || firstUser.attempt) title = "Worksheet photo";
    }
  }
  return { title, kind: isCoach ? "coach" : "chat" };
}

// Remembers which conversation was open so a refresh reopens it instead of
// dropping the user into a blank new chat.
const ACTIVE_KEY = "ceal:activeConversationId";

function rememberActive(id: string | null) {
  if (typeof window === "undefined") return;
  if (id) window.localStorage.setItem(ACTIVE_KEY, id);
  else window.localStorage.removeItem(ACTIVE_KEY);
}

function ChatPanel() {
  const { profile, session } = useAuth();
  const [messages, setMessages] = useState<ThreadMessage[]>([]);
  const [busy, setBusy] = useState(false);
  const [busyKind, setBusyKind] = useState<"chat" | "coach" | null>(null);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [listLoading, setListLoading] = useState(true);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);
  const composerRef = useRef<ComposerHandle>(null);

  // Synchronous mirror of activeId + guards so the save effect never races into
  // creating two rows for the same conversation.
  const activeIdRef = useRef<string | null>(null);
  const savingRef = useRef(false);
  const skipNextSaveRef = useRef(false);

  const band = gradeBand(profile?.grade);
  const userId = session?.user?.id ?? null;

  const refreshConversations = useCallback(async () => {
    const list = await listConversations();
    setConversations(list);
    setListLoading(false);
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, busy, busyKind]);

  // Load the conversation list once the user is known.
  useEffect(() => {
    if (!userId) return;
    void refreshConversations();
  }, [userId, refreshConversations]);

  // Persist once per completed turn: create on first turn, update after.
  useEffect(() => {
    if (busy || !userId || messages.length === 0 || savingRef.current) return;
    if (skipNextSaveRef.current) {
      skipNextSaveRef.current = false;
      return;
    }

    const persist = async () => {
      savingRef.current = true;
      try {
        const { title, kind } = deriveMeta(messages);
        if (activeIdRef.current === null) {
          const id = await createConversation({
            userId,
            title,
            kind,
            messages,
          });
          if (id) {
            activeIdRef.current = id;
            setActiveId(id);
            rememberActive(id);
          }
        } else {
          await saveThread(activeIdRef.current, messages, { title, kind });
        }
        await refreshConversations();
      } finally {
        savingRef.current = false;
      }
    };

    void persist();
  }, [messages, busy, userId, refreshConversations]);

  // On load, reopen the last active conversation (survives refresh).
  useEffect(() => {
    if (!userId || activeIdRef.current !== null) return;
    const saved =
      typeof window !== "undefined"
        ? window.localStorage.getItem(ACTIVE_KEY)
        : null;
    if (!saved) return;

    let cancelled = false;
    (async () => {
      const thread = await loadConversation(saved);
      if (cancelled) return;
      if (thread.length > 0) {
        skipNextSaveRef.current = true;
        activeIdRef.current = saved;
        setActiveId(saved);
        setMessages(thread);
      } else {
        // Stale/foreign id (e.g. deleted, or different account) -> forget it.
        rememberActive(null);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [userId]);

  function startNewChat() {
    activeIdRef.current = null;
    setActiveId(null);
    setMessages([]);
    setSidebarOpen(false);
    rememberActive(null);
  }

  async function resume(id: string) {
    setSidebarOpen(false);
    if (id === activeIdRef.current) return;
    const thread = await loadConversation(id);
    skipNextSaveRef.current = true;
    activeIdRef.current = id;
    setActiveId(id);
    setMessages(thread);
    rememberActive(id);
  }

  async function handleRename(id: string, title: string) {
    await renameConversation(id, title);
    await refreshConversations();
  }

  async function handleDelete(id: string) {
    await deleteConversation(id);
    if (id === activeIdRef.current) {
      activeIdRef.current = null;
      setActiveId(null);
      setMessages([]);
      rememberActive(null);
    }
    await refreshConversations();
  }

  function push(...items: ThreadMessage[]) {
    setMessages((prev) => [...prev, ...items]);
  }

  async function runCoach(payload: ComposerPayload) {
    const { text, attempt, file } = payload;
    const imageUrl = file ? URL.createObjectURL(file) : undefined;
    push({
      id: newId(),
      kind: "user",
      text: text || (file ? "Worksheet photo" : ""),
      attempt: attempt || null,
      imageUrl,
    });
    setBusy(true);
    setBusyKind("coach");
    try {
      // Webhook boundary: field must be named `text` (not problem_text).
      const result = await requestCoaching({
        text: text || undefined,
        attempt: attempt || null,
        file,
        grade: profile?.grade ?? null,
      });
      if (isRefusal(result)) {
        push({
          id: newId(),
          kind: "refusal",
          text: result.refusal,
          reason: result.reason_code,
        });
      } else {
        push({
          id: newId(),
          kind: "session",
          session: result as SessionResponse,
        });
      }
    } catch (err) {
      push({
        id: newId(),
        kind: "assistant",
        text:
          err instanceof Error
            ? `Couldn't build a coaching session: ${err.message}`
            : "Couldn't build a coaching session.",
      });
    } finally {
      setBusy(false);
      setBusyKind(null);
    }
  }

  async function runChat(text: string) {
    push({ id: newId(), kind: "user", text });
    setBusy(true);
    setBusyKind("chat");
    try {
      const history = [
        ...messages
          .filter((m) => m.kind === "user" || m.kind === "assistant")
          .map((m) => ({
            role: m.kind === "user" ? ("user" as const) : ("assistant" as const),
            content: m.kind === "user" || m.kind === "assistant" ? m.text : "",
          })),
        { role: "user" as const, content: text },
      ].filter((m) => m.content);

      const reply = await requestChat(history);
      push({ id: newId(), kind: "assistant", text: reply });
    } catch (err) {
      push({
        id: newId(),
        kind: "assistant",
        text:
          err instanceof Error
            ? `Chat hiccup: ${err.message}`
            : "Chat hiccup. Try again.",
      });
    } finally {
      setBusy(false);
      setBusyKind(null);
    }
  }

  async function runStuckRevision(
    session: SessionResponse,
    feedback: string,
    hintsSeen: number,
  ) {
    const gen = (session.revision_generation ?? 0) + 1;
    if (gen > 2) return;

    push({
      id: newId(),
      kind: "user",
      text: `Still stuck: ${feedback}`,
    });
    setBusy(true);
    setBusyKind("coach");
    try {
      const result = await requestCoaching({
        text: session.problem_text,
        attempt: null,
        grade: profile?.grade ?? null,
        revision: {
          reason: "user_stuck",
          findings: [
            {
              rule: "user_feedback",
              severity: "info",
              message: feedback,
              where: "overall",
            },
          ],
          prior_session_id: session.session_id,
          hints_seen: hintsSeen,
          generation: gen,
        },
      });
      if (isRefusal(result)) {
        push({
          id: newId(),
          kind: "refusal",
          text: result.refusal,
          reason: result.reason_code,
        });
      } else {
        push({
          id: newId(),
          kind: "session",
          session: result as SessionResponse,
        });
      }
    } catch (err) {
      push({
        id: newId(),
        kind: "assistant",
        text:
          err instanceof Error
            ? `Couldn't rebuild hints: ${err.message}`
            : "Couldn't rebuild hints.",
      });
    } finally {
      setBusy(false);
      setBusyKind(null);
    }
  }

  return (
    <div
      data-band={band}
      className="app-atmosphere flex h-[100dvh] overflow-hidden"
    >
      <HistorySidebar
        conversations={conversations}
        activeId={activeId}
        loading={listLoading}
        mobileOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        onNewChat={startNewChat}
        onSelect={resume}
        onRename={handleRename}
        onDelete={handleDelete}
      />

      <div className="flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden">
        <SiteHeader
          width="thread"
          left={<MobileMenuButton onClick={() => setSidebarOpen(true)} />}
          right={<AccountMenu />}
        />

        <div className="mx-auto flex min-h-0 w-full max-w-3xl flex-1 flex-col overflow-hidden px-4 sm:px-5">
          <div className="min-h-0 flex-1 overflow-y-auto py-2 sm:py-3">
            {messages.length === 0 ? (
              <ChatEmptyState
                onPrime={(payload) => composerRef.current?.prime(payload)}
              />
            ) : (
              <MessageList
                messages={messages}
                stuckBusy={busy && busyKind === "coach"}
                onSessionStuck={(session, feedback, hintsSeen) => {
                  void runStuckRevision(session, feedback, hintsSeen);
                }}
              />
            )}
            {busy && busyKind === "coach" && <CoachStatus />}
            {busy && busyKind === "chat" && (
              <div className="mt-3 self-start rounded-full bg-white/80 px-3 py-1.5 text-xs font-semibold text-[var(--color-muted)]">
                Rad is thinking…
              </div>
            )}
            <div ref={bottomRef} />
          </div>

          <div className="shrink-0 pb-[max(0.35rem,env(safe-area-inset-bottom))] pt-1">
            <Composer
              ref={composerRef}
              busy={busy}
              onSendChat={runChat}
              onSendCoach={runCoach}
            />
          </div>
        </div>
      </div>
    </div>
  );
}
