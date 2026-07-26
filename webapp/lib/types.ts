// CEAL session contract mirror (see shared/schemas/models.py -> SessionResponse).
// Kept in sync manually; only the fields the FE renders are typed here.

export interface Hint {
  level: number;
  text: string;
  targets_mistake?: boolean;
}

export interface PracticeTwin {
  problem_text: string;
  parent_answer: string;
  difficulty?: string | null;
  /** Parent-only; empty when omitted. */
  solution_steps?: string[];
}

export interface Diagnosis {
  detected: boolean;
  misconception: string;
  addressed_in_hint: number;
}

export type RevisionReason = "guardrail_failed" | "user_stuck";

export interface RevisionFinding {
  rule: string;
  severity: string;
  message: string;
  where?: string | null;
}

export interface SessionRevision {
  reason: RevisionReason;
  findings: RevisionFinding[];
  prior_session_id?: string | null;
  hints_seen?: number | null;
  generation?: number;
}

export interface SessionResponse {
  session_id: string;
  skill: string;
  problem_text: string;
  hints: Hint[];
  practice_twins: PracticeTwin[];
  // Parent-only fields (revealed behind the PIN gate):
  parent_answer: string;
  solution_steps: string[];
  concept_summary: string;
  teaching_notes: string;
  diagnosis?: Diagnosis | null;
  misconceptions_used: string[];
  spoil_check_passed: boolean;
  rag_hit: boolean;
  grounding: "rag" | "generic_fallback";
  // Added by the n8n Respond Session node:
  output_guardrails?: { passed: boolean; reason_code: string | null };
  // Revision lineage (defaults = cold / original session):
  revision_of?: string | null;
  revision_reason?: RevisionReason | null;
  revision_generation?: number;
  soft_repaired?: boolean;
}

// Refusal shape returned by the webhook when guardrails block input, or when a
// handwritten image is uploaded.
export interface RefusalResponse {
  allowed: false;
  reason_code: string | null;
  refusal: string;
  vision?: { label: string; confidence: number };
}

export type CoachResult = SessionResponse | RefusalResponse;

export function isRefusal(r: CoachResult): r is RefusalResponse {
  return (r as RefusalResponse).allowed === false;
}
