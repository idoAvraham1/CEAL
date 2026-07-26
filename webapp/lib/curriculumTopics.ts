/** Kid-friendly curriculum guide copy for grades 5–9 (MoE-aligned). */

export type TopicStatus = "covered" | "pending";

export type CurriculumTopic = {
  title: string;
  blurb: string;
  status: TopicStatus;
};

export type GradeBand = 5 | 6 | 7 | 8 | 9;

export const MOE_LINKS = [
  {
    label: "Official plan — elementary (grades 5–6)",
    href: "https://pop.education.gov.il/tchumey_daat/matmatika/yesodi/oraat-math/tohnit-limudim/",
  },
  {
    label: "Official plan — middle school (grades 7–9)",
    href: "https://pop.education.gov.il/tchumey_daat/matmatika/chativat-beynayim/teaching-mathematics/tohnit-limudim/",
  },
  {
    label: "Current teaching layout (Ministry PDF)",
    href: "https://meyda.education.gov.il/files/Pop/0files/matmatika/Chativat-Beynayim/tashpav/prisa.pdf",
  },
] as const;

export const CURRICULUM_BY_GRADE: Record<GradeBand, CurriculumTopic[]> = {
  5: [
    {
      title: "Fractions",
      blurb:
        "Working with parts of a whole — adding, subtracting, multiplying, and dividing fractions.",
      status: "covered",
    },
    {
      title: "Decimals",
      blurb:
        "Calculating with tenths and hundredths, the way money and measurements often appear.",
      status: "covered",
    },
    {
      title: "Percentages",
      blurb: 'Finding a percent of a number — for example, "what is 20% of 80?"',
      status: "covered",
    },
    {
      title: "Ratios",
      blurb: "Comparing amounts (“2 to 3”), unit rates, and simple proportions.",
      status: "covered",
    },
    {
      title: "Perimeter and area",
      blurb: "Measuring the distance around a shape and the space inside it.",
      status: "covered",
    },
    {
      title: "Statistics basics",
      blurb: "Understanding averages and simple ways to summarize a set of numbers.",
      status: "covered",
    },
  ],
  6: [
    {
      title: "Fractions and decimals",
      blurb: "Deeper work with parts of a whole, including mixed numbers and money-style decimals.",
      status: "covered",
    },
    {
      title: "Percentages",
      blurb: "Finding a percent of a number and reading everyday percent language.",
      status: "covered",
    },
    {
      title: "Ratios",
      blurb: "Comparing amounts, unit rates, and simple proportions.",
      status: "covered",
    },
    {
      title: "Negative numbers",
      blurb:
        "Signed numbers on the number line — temperatures, gains and losses, and how the operations work.",
      status: "covered",
    },
    {
      title: "Order of operations",
      blurb: "Knowing which step to do first so multi-step calculations come out right.",
      status: "covered",
    },
    {
      title: "Perimeter, area, and circles",
      blurb: "Shape measurements, including circumference and area with π.",
      status: "covered",
    },
  ],
  7: [
    {
      title: "Negative numbers",
      blurb:
        "Signed numbers on the number line — temperatures, gains and losses, and how the operations work.",
      status: "covered",
    },
    {
      title: "Algebraic expressions",
      blurb: "Using letters for unknowns, simplifying expressions, and plugging in values.",
      status: "covered",
    },
    {
      title: "Linear equations",
      blurb: 'Solving "find x" problems with one unknown, one clear step at a time.',
      status: "covered",
    },
    {
      title: "Angles and triangles",
      blurb:
        "How angles relate to each other, and the basic facts about triangles used in geometry.",
      status: "covered",
    },
    {
      title: "Circles",
      blurb: "Circumference and area — using π with radius and diameter.",
      status: "covered",
    },
    {
      title: "Congruent triangles",
      blurb:
        "When two triangles are the same size and shape — the matching rules from geometry class.",
      status: "pending",
    },
  ],
  8: [
    {
      title: "Linear functions and graphs",
      blurb:
        "Reading and drawing straight-line graphs — slope, intercept, and what the line means in a problem.",
      status: "covered",
    },
    {
      title: "Exponents and powers",
      blurb: "Rules for working with powers, like multiplying and dividing numbers with exponents.",
      status: "covered",
    },
    {
      title: "Square roots",
      blurb: "Undoing squares and simplifying simple root expressions.",
      status: "covered",
    },
    {
      title: "Similar triangles",
      blurb: "Same shape, different size — matching sides stay in proportion.",
      status: "covered",
    },
    {
      title: "Congruent triangles",
      blurb:
        "When two triangles are the same size and shape — the matching rules from geometry class.",
      status: "pending",
    },
    {
      title: "Systems of equations",
      blurb: "Two equations and two unknowns — finding the pair of values that fits both.",
      status: "pending",
    },
  ],
  9: [
    {
      title: "Pythagorean theorem",
      blurb:
        "Finding a missing side in a right triangle using the a² + b² = c² relationship.",
      status: "covered",
    },
    {
      title: "Similar triangles",
      blurb: "Same shape, different size — matching sides stay in proportion.",
      status: "covered",
    },
    {
      title: "Exponents and square roots",
      blurb: "Power rules and roots that show up again in grade 9 algebra and geometry.",
      status: "covered",
    },
    {
      title: "Quadratic equations",
      blurb: "Grade 9 equations with x² — the classic parabola family and how to solve them.",
      status: "pending",
    },
    {
      title: "Systems of equations",
      blurb: "Two equations and two unknowns — finding the pair of values that fits both.",
      status: "pending",
    },
    {
      title: "Probability",
      blurb: "How likely a simple event is — coins, dice, and everyday chance language.",
      status: "pending",
    },
  ],
};

export function coveredCount(topics: CurriculumTopic[]): number {
  return topics.filter((t) => t.status === "covered").length;
}
