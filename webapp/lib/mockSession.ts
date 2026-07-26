import type { SessionResponse } from "@/lib/types";

// Sample session lifted from session-preview.html: used when NEXT_PUBLIC_USE_MOCK
// is on (or the webhook is unreachable) so the UI is fully playable offline.
export const MOCK_SESSION: SessionResponse = {
  session_id: "e8513655-d262-414d-b695-d636e86039c7",
  skill: "percent_of_number",
  problem_text: "What is 20% of 80?",
  diagnosis: {
    detected: true,
    misconception:
      "You treated \u201c20%\u201d as the number 20 and subtracted, instead of converting 20% to 0.2 first.",
    addressed_in_hint: 1,
  },
  hints: [
    {
      level: 1,
      text: "Notice \u201c20%\u201d isn\u2019t the whole story \u2014 a percent has to be turned into a fraction or decimal before you use it. What is 20% written as a decimal?",
      targets_mistake: true,
    },
    {
      level: 2,
      text: "Once you have that decimal, \u201cof 80\u201d tells you the operation to use. Which operation does \u201cof\u201d usually mean here?",
    },
    {
      level: 3,
      text: "Set it up: multiply your decimal by 80. Do the multiplication, then ask yourself \u2014 should the answer be bigger or smaller than 80?",
    },
  ],
  practice_twins: [
    {
      problem_text: "What is 10% of 50?",
      parent_answer: "5",
      difficulty: "warm_up",
      solution_steps: [
        "10% means 10 \u00f7 100 = 0.1.",
        "0.1 \u00d7 50 = 5.",
      ],
    },
    {
      problem_text:
        "A jacket costs 120 shekels. It is 25% off. How many shekels is the discount?",
      parent_answer: "30",
      difficulty: "stretch",
      solution_steps: [
        "25% = 0.25.",
        "Discount = 0.25 \u00d7 120 = 30 shekels.",
      ],
    },
  ],
  parent_answer: "16",
  solution_steps: [
    "Convert the percent: 20% = 20 \u00f7 100 = 0.2.",
    "\u201cof 80\u201d means multiply: 0.2 \u00d7 80.",
    "0.2 \u00d7 80 = 16.",
    "Sanity check: 20% is a small part of 80, and 16 is well under 80. \u2713",
  ],
  concept_summary:
    "Finding a percent of a number is core to grade 6\u20137 proportional reasoning. The reliable method is: convert the percent to a decimal (or fraction over 100), then multiply. The same skill powers discounts, tax and tips later on.",
  teaching_notes:
    "They know how to multiply \u2014 the gap is the percent\u2192decimal conversion. Reinforce that step.",
  misconceptions_used: [
    "reading 20% as the integer 20",
    "subtracting instead of multiplying",
  ],
  spoil_check_passed: true,
  rag_hit: true,
  grounding: "rag",
  revision_generation: 0,
  soft_repaired: false,
  output_guardrails: { passed: true, reason_code: null },
};
