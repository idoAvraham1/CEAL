export type GradeBand = "younger" | "older";

// Grades 5-6 get the warmer accent; 7-9 get the calmer indigo. Default: older.
export function gradeBand(grade: number | null | undefined): GradeBand {
  if (grade != null && grade <= 6) return "younger";
  return "older";
}
