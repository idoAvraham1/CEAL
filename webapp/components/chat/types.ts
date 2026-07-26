export type ThreadMessage =
  | {
      id: string;
      kind: "user";
      text: string;
      attempt?: string | null;
      imageUrl?: string;
    }
  | {
      id: string;
      kind: "assistant";
      text: string;
    }
  | {
      id: string;
      kind: "refusal";
      text: string;
      reason?: string | null;
    }
  | {
      id: string;
      kind: "session";
      // SessionResponse serialized via SessionCard; kept loose here to avoid cycles
      session: import("@/lib/types").SessionResponse;
    }
  | {
      id: string;
      kind: "system";
      text: string;
    };

export function newId(): string {
  return `${Date.now()}-${Math.random().toString(36).slice(2, 9)}`;
}
