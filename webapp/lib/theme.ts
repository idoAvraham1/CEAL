export type GradeBand = "younger" | "older";

// Grades 5-6 get warmer paper and denser padding; 7-9 keep the default paper.
// Primary accent is constant for every user (see globals.css [data-band]).
export function gradeBand(grade: number | null | undefined): GradeBand {
  if (grade != null && grade <= 6) return "younger";
  return "older";
}
