import { getSupabaseBrowserClient } from "@/lib/supabase/client";
import type { ThreadMessage } from "@/components/chat/types";

export type ConversationKind = "chat" | "coach";

export interface ConversationSummary {
  id: string;
  title: string;
  kind: ConversationKind;
  updated_at: string;
}

interface SavePatch {
  title?: string;
  kind?: ConversationKind;
}

// Strip the ephemeral blob: URL from image turns before persisting -- it is
// dead on reload, so storing it would be misleading. MessageList falls back to
// "Worksheet photo" text when imageUrl is absent.
function sanitize(messages: ThreadMessage[]): ThreadMessage[] {
  return messages.map((m) => {
    if (m.kind === "user" && m.imageUrl) {
      const { imageUrl: _drop, ...rest } = m;
      return rest;
    }
    return m;
  });
}

export async function listConversations(): Promise<ConversationSummary[]> {
  const supabase = getSupabaseBrowserClient();
  if (!supabase) return [];
  const { data, error } = await supabase
    .from("conversations")
    .select("id, title, kind, updated_at")
    .order("updated_at", { ascending: false });
  if (error) {
    console.error("listConversations failed:", error.message);
    return [];
  }
  return (data as ConversationSummary[]) ?? [];
}

export async function loadConversation(id: string): Promise<ThreadMessage[]> {
  const supabase = getSupabaseBrowserClient();
  if (!supabase) return [];
  const { data, error } = await supabase
    .from("conversations")
    .select("messages")
    .eq("id", id)
    .single();
  if (error) {
    console.error("loadConversation failed:", error.message);
    return [];
  }
  return ((data?.messages as ThreadMessage[]) ?? []) as ThreadMessage[];
}

export async function createConversation(args: {
  userId: string;
  title: string;
  kind: ConversationKind;
  messages: ThreadMessage[];
}): Promise<string | null> {
  const supabase = getSupabaseBrowserClient();
  if (!supabase) return null;
  const { data, error } = await supabase
    .from("conversations")
    .insert({
      user_id: args.userId,
      title: args.title,
      kind: args.kind,
      messages: sanitize(args.messages),
    })
    .select("id")
    .single();
  if (error) {
    console.error("createConversation failed:", error.message);
    return null;
  }
  return (data?.id as string) ?? null;
}

export async function saveThread(
  id: string,
  messages: ThreadMessage[],
  patch?: SavePatch,
): Promise<void> {
  const supabase = getSupabaseBrowserClient();
  if (!supabase) return;
  const { error } = await supabase
    .from("conversations")
    .update({
      messages: sanitize(messages),
      updated_at: new Date().toISOString(),
      ...(patch?.title ? { title: patch.title } : {}),
      ...(patch?.kind ? { kind: patch.kind } : {}),
    })
    .eq("id", id);
  if (error) console.error("saveThread failed:", error.message);
}

export async function renameConversation(
  id: string,
  title: string,
): Promise<void> {
  const supabase = getSupabaseBrowserClient();
  if (!supabase) return;
  const { error } = await supabase
    .from("conversations")
    .update({ title })
    .eq("id", id);
  if (error) console.error("renameConversation failed:", error.message);
}

export async function deleteConversation(id: string): Promise<void> {
  const supabase = getSupabaseBrowserClient();
  if (!supabase) return;
  const { error } = await supabase.from("conversations").delete().eq("id", id);
  if (error) console.error("deleteConversation failed:", error.message);
}
