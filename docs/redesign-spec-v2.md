# CEAL Redesign Spec v2

**Status:** Implementation-ready specification
**Scope:** Frontend only (`webapp/`). No backend service, API contract, database schema, or business logic changes.
**Audience:** The implementation agent. This document is self-contained. You do not need any other context to execute it.

---

## 0. Read this first

### 0.1 What you are working on

CEAL is a math tutoring web app for grades 5 to 9 (students aged roughly 8 to 15). It gives progressive hints instead of answers. The final answer and worked solution sit behind a 4-digit parent PIN.

### 0.2 The codebase as it exists today

Verified inventory. Do not assume anything beyond this.

- **Framework:** Next.js 16.2.11, React 19.2.4, App Router.
- **Styling:** Tailwind CSS v4. **There is no `tailwind.config.js` or `tailwind.config.ts`.** All design tokens live in `webapp/app/globals.css` inside an `@theme { }` block (Tailwind v4 CSS-first config) plus a `:root { }` block. PostCSS config is `webapp/postcss.config.mjs` and contains only the `@tailwindcss/postcss` plugin.
- **Fonts:** Loaded via `next/font/google` in `webapp/app/layout.tsx`. Currently Figtree (`--font-figtree`) and Literata (`--font-literata`).
- **Component primitives:** There are none. There is no `components/ui/` folder, no `Button.tsx`, no `Card.tsx`. Styling is a hybrid of semantic CSS classes defined in `globals.css` (`.btn-accent`, `.btn-ghost`, `.field`, `.ceal-card`, `.ceal-hint`, `.desk-tile`, `.chip`, `.bubble-user`) plus inline Tailwind utilities plus occasional inline `style={{}}`.
- **Installed libraries relevant to this work:** `katex@^0.18.1` is already a dependency and `katex/dist/katex.min.css` is already imported at the top of `globals.css`. There is no `react-katex`, no `react-markdown`, no `remark-math`, no `clsx`, no `class-variance-authority`, no Radix, no Framer Motion.

### 0.3 Full file map of the frontend

```
webapp/
  app/
    globals.css            <- ALL design tokens live here
    layout.tsx             <- fonts + metadata
    page.tsx               <- landing page "/"
    login/page.tsx
    signup/page.tsx
    for-parents/page.tsx
    chat/page.tsx          <- logged-in product, includes its own inline header
    api/chat/route.ts      <- Next route handler, contains user-visible fallback strings
    api/coach/route.ts     <- Next route handler, proxy only
  components/
    AppShell.tsx           <- PageFrame, SiteHeader, AppShell, SiteFooter
    AuthLayout.tsx         <- two-column shell for /login and /signup
    Badges.tsx
    HeroPreview.tsx        <- landing hero mock card
    HintList.tsx           <- hint ladder + lock states
    Icons.tsx              <- 11 inline SVG icons
    Mascot.tsx             <- inline SVG character "Rad"
    MathText.tsx           <- KaTeX renderer (CONTAINS THE MATH BUG)
    ParentGate.tsx         <- PIN gate + revealed solution
    RequireAuth.tsx
    SessionCard.tsx        <- the live coaching session card
    TwinWidget.tsx         <- practice twin input + Check button
    chat/
      ChatEmptyState.tsx   <- four starter tiles
      CoachStatus.tsx      <- rotating "Reading the problem..." status
      Composer.tsx         <- message input, Attach photo, Coach, Send
      HistorySidebar.tsx   <- conversation list sidebar
      MessageList.tsx
      types.ts
  lib/
    api.ts, auth.tsx, conversations.ts, mockSession.ts, pin.ts,
    theme.ts, types.ts, supabase/client.ts, supabase/middleware.ts
```

### 0.4 Two things that are not bugs, so do not "fix" them

1. **The dark circle with the letter "N" in the bottom-left corner of every screen is the Next.js dev tools indicator.** It is injected by the framework in development only. It is not in `HistorySidebar.tsx` or any other file, it is not an avatar, and it never ships to production. If you want it hidden while taking screenshots, set `devIndicators: false` in `webapp/next.config.ts`. That is optional and cosmetic.
2. **There is no existing avatar component anywhere in the app.** `HistorySidebar.tsx` has no footer and no user element. The avatar described in section 5 of this document is net-new, not a restyle.

### 0.5 Voice rules that apply to every string you write or edit

These are absolute.

1. **Never use the em dash character (Unicode U+2014).** Not in UI copy, not in component names, not in comments you write, not in commit messages. Use a period, a comma, a colon, parentheses, or rewrite the sentence. This document itself contains zero em dash characters; where it needs to quote existing code that has one, it writes the token `\u2014` instead.
2. **Never use the words "grown-up", "grown up", "grownup", "Parents only", or "parent-only" in user-facing text.** The audience includes 13 to 15 year olds and this phrasing reads as babyish to them.
3. **The PIN mechanic has exactly one name.** Call it **"parent PIN"** on first mention in a given surface and **"PIN"** on subsequent mentions. Never "code", never "grown-up code", never "parent code", never "secret code".
4. **Student-facing copy addresses the student directly as "you".** Do not talk about students in the third person ("Kids work the method") on surfaces students read.
5. **Parent-facing surfaces (`/for-parents`, the parent PIN field on `/signup`) may address parents directly** ("You set a 4-digit PIN"). That is correct and stays. The ban is on the babyish framing, not on the existence of parents.

---

## 1. Color system

Replace the entire `@theme` and `:root` colour section of `webapp/app/globals.css`.

### 1.1 Design rationale (so you apply the tokens correctly, not mechanically)

The product has two distinct semantic layers and the colour system encodes that difference:

- **Teal is the student layer.** Coaching, hints, practice, progress, primary actions.
- **Plum is the solution layer.** The PIN gate, locked content, the revealed worked solution, and the entire `/for-parents` page.

This is the single most important idea in the palette. Today everything including the lock UI is the same teal (`--color-lock` is set to the same hex as `--color-brand`), which is why the product reads as one flat colour. Do not collapse these two layers back together.

Amber is reserved exclusively for warnings and misconception callouts. Green is reserved exclusively for correct answers. Neither is a brand colour and neither should appear as decoration.

The base is a warm paper off-white, not the current cool grey-green and not stark white. White is reserved for elevated product surfaces so those surfaces actually lift off the page.

### 1.2 Neutrals

| Token | Hex | Use |
| --- | --- | --- |
| `--paper` | `#F4F1EA` | Page background. Warm off-white. |
| `--paper-deep` | `#E9E4D8` | Bottom of page gradients, sunken wells, sidebar background. |
| `--surface` | `#FFFFFF` | Elevated product cards only. |
| `--surface-sunken` | `#FAF8F2` | Inset areas inside a white card (hint bodies, twin bodies, attachment previews). |
| `--ink` | `#1B2321` | Primary text. Contrast on `--paper` is 14.2:1. |
| `--ink-muted` | `#5B635F` | Secondary text, labels, body copy on marketing pages. Contrast on `--paper` is 5.5:1. |
| `--ink-faint` | `#8B928E` | **Non-essential only.** Placeholders, decorative icons, timestamps. Contrast on white is 3.2:1, which fails AA for small body text. Never use it for text a user must read. |
| `--line` | `#DFD8C9` | Default hairline borders. |
| `--line-strong` | `#CBC2B0` | Section rules, editorial card top rules, dividers that need to read at a glance. |

### 1.3 Primary accent: Marker Teal

| Token | Hex |
| --- | --- |
| `--primary-50` | `#E8F3F1` |
| `--primary-100` | `#CBE4E0` |
| `--primary-200` | `#9FCDC7` |
| `--primary-400` | `#2E8C84` |
| `--primary-500` | `#12726B` |
| `--primary-600` | `#0E5F59` |
| `--primary-700` | `#0A4B47` |
| `--primary-900` | `#06302E` |

`--primary-500` on white is 5.84:1, so white text on a `--primary-500` fill passes AA at all sizes.

**Interaction states for anything using primary as a fill:**

| State | Value |
| --- | --- |
| Default | background `--primary-500`, text `#FFFFFF` |
| Hover | background `--primary-600` |
| Active / pressed | background `--primary-700`, plus `transform: translateY(1px)` |
| Focus visible | `outline: 2px solid var(--primary-500); outline-offset: 2px` |
| Disabled | background `#C7D2CF`, text `#7A8582`, `cursor: not-allowed`, no transform, no hover response |

**Do not implement disabled as `opacity: 0.5`.** That is what the current `.btn-accent:disabled` does and it is a large part of why the buttons read as unstyled. Disabled gets its own real colour values.

### 1.4 Secondary accent: Solution Plum

| Token | Hex |
| --- | --- |
| `--secondary-50` | `#F5EDF8` |
| `--secondary-100` | `#E7D6EE` |
| `--secondary-500` | `#7B3F91` |
| `--secondary-600` | `#67337A` |
| `--secondary-700` | `#522863` |

`--secondary-500` on white is 7.1:1.

**Where plum is allowed, and nowhere else:**

- `components/ParentGate.tsx`: the entire gate, the Unlock button, the revealed answer, the "Unlocked" pill.
- `webapp/app/signup/page.tsx`: the parent PIN card (currently uses `--color-lock`).
- `components/HeroPreview.tsx`: the locked footer strip.
- `webapp/app/for-parents/page.tsx`: page accent, icon chips, and the primary CTA on that page.
- `components/HintList.tsx`: **no.** Locked hints stay neutral. A locked hint is not the solution layer, it is a not-yet-earned student surface. Keep it grey.

State ramp mirrors primary: default `--secondary-500`, hover `--secondary-600`, active `--secondary-700`, disabled uses the same `#C7D2CF` / `#7A8582` pair as primary.

### 1.5 Semantic colours

| Token | Hex | Use |
| --- | --- | --- |
| `--good` | `#2E7D4F` | Correct twin answer, spoiler-free badge. |
| `--good-soft` | `#E4F2E9` | Fill behind a correct answer. |
| `--warn` | `#B4530A` | Misconception callout, form errors, wrong answer feedback. |
| `--warn-soft` | `#FDF1E3` | Fill behind a misconception callout. |

### 1.6 Grade band behaviour: change this

`webapp/lib/theme.ts` exports `gradeBand(grade)` returning `"younger"` (grade 5 and 6) or `"older"`. `webapp/app/chat/page.tsx` sets `data-band={band}` on the chat root. Today `[data-band="younger"]` overrides `--accent` and `--color-brand` to amber `#c45f14`, which means **the product's primary brand colour changes depending on who logs in.** That is not a design system, and it also collides with amber's warning semantics.

**Fix:** the primary accent is constant for every user. The band selector keeps existing but only controls density and warmth of the page background:

```css
[data-band="younger"] {
  --paper: #F6F2E8;
  --card-pad: 20px;
  --text-body: 16px;
}
[data-band="older"] {
  --paper: #F4F1EA;
  --card-pad: 16px;
  --text-body: 15px;
}
```

### 1.7 Elevation and radius

```css
--radius-sm: 8px;
--radius-md: 12px;
--radius-lg: 16px;
--radius-xl: 20px;
--radius-full: 999px;

--shadow-flat:   none;
--shadow-raised: 0 1px 2px rgba(27, 35, 33, 0.05), 0 4px 12px rgba(27, 35, 33, 0.05);
--shadow-float:  0 2px 4px rgba(27, 35, 33, 0.05), 0 12px 32px rgba(27, 35, 33, 0.09);
```

`--shadow-flat` is for editorial cards, `--shadow-raised` for product cards, `--shadow-float` for dropdowns, popovers, and the composer bar.

### 1.8 Spacing

Keep the existing scale and add two steps:

```css
--space-0-5: 2px;
--space-1: 4px;
--space-2: 8px;
--space-3: 16px;
--space-4: 24px;
--space-5: 32px;
--space-6: 48px;
--space-7: 64px;
```

### 1.9 Token naming migration

The current file uses `--color-paper`, `--color-ink`, `--color-muted`, `--color-line`, `--color-brand`, `--color-lock`, `--accent`, `--accent-soft`, `--accent-deep`, `--accent-ink`. These names are referenced across roughly 15 component files as Tailwind arbitrary values such as `text-[var(--color-muted)]`.

**Do not do a global find-and-replace of variable names.** That is high-risk churn for zero visual gain. Instead, keep the old names alive as aliases pointing at the new palette, and use the new names in code you touch:

```css
@theme {
  /* new canonical tokens */
  --color-paper: #F4F1EA;
  --color-paper-deep: #E9E4D8;
  --color-surface: #FFFFFF;
  --color-surface-sunken: #FAF8F2;
  --color-ink: #1B2321;
  --color-ink-muted: #5B635F;
  --color-ink-faint: #8B928E;
  --color-line: #DFD8C9;
  --color-line-strong: #CBC2B0;

  --color-primary-50: #E8F3F1;
  --color-primary-100: #CBE4E0;
  --color-primary-200: #9FCDC7;
  --color-primary-400: #2E8C84;
  --color-primary-500: #12726B;
  --color-primary-600: #0E5F59;
  --color-primary-700: #0A4B47;
  --color-primary-900: #06302E;

  --color-secondary-50: #F5EDF8;
  --color-secondary-100: #E7D6EE;
  --color-secondary-500: #7B3F91;
  --color-secondary-600: #67337A;
  --color-secondary-700: #522863;

  --color-good: #2E7D4F;
  --color-good-soft: #E4F2E9;
  --color-warn: #B4530A;
  --color-warn-soft: #FDF1E3;

  --font-sans: var(--font-plex-sans), ui-sans-serif, system-ui, sans-serif;
  --font-serif: var(--font-literata), ui-serif, Georgia, serif;
  --font-mono: var(--font-plex-mono), ui-monospace, SFMono-Regular, monospace;
}

:root {
  /* compatibility aliases: existing components keep working unchanged */
  --color-card: var(--color-surface);
  --color-muted: var(--color-ink-muted);
  --color-brand: var(--color-primary-500);
  --color-brand-soft: var(--color-primary-50);
  --accent: var(--color-primary-500);
  --accent-soft: var(--color-primary-50);
  --accent-deep: var(--color-primary-700);
  --accent-ink: #FFFFFF;

  /* the lock layer now diverges from the brand layer */
  --color-lock: var(--color-secondary-500);
  --color-lock-soft: var(--color-secondary-50);
}
```

Because `--color-lock` is already used consistently by `ParentGate.tsx`, `HeroPreview.tsx`, `signup/page.tsx`, and `for-parents/page.tsx`, repointing that one alias to plum delivers the entire student layer versus solution layer split in a single line.

---

## 2. Type system

### 2.1 Font changes

Edit `webapp/app/layout.tsx`.

- **Keep Literata** as the display and heading serif. It is a reading serif with a schoolbook character and it is doing real work.
- **Replace Figtree with IBM Plex Sans** as the UI and body sans. Figtree is a generic geometric sans and it is a large part of why the product reads as a template. IBM Plex Sans has a technical, educational voice, a distinctive lowercase `a` and `g`, and much better numerals for a math product.
- **Add IBM Plex Mono** for numeric input and numeric output only.

```tsx
import { IBM_Plex_Sans, IBM_Plex_Mono, Literata } from "next/font/google";

const plexSans = IBM_Plex_Sans({
  variable: "--font-plex-sans",
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
});

const plexMono = IBM_Plex_Mono({
  variable: "--font-plex-mono",
  subsets: ["latin"],
  weight: ["500", "600"],
});

const literata = Literata({
  variable: "--font-literata",
  subsets: ["latin"],
  weight: ["500", "600", "700"],
});
```

Apply all three variables to the `<html>` className. Remove the Figtree import and the `--font-figtree` variable entirely.

### 2.2 Size scale

Add to `:root` in `globals.css`. Every size ships with its line height and letter spacing.

| Token | Size / line height | Tracking | Use |
| --- | --- | --- | --- |
| `--text-eyebrow` | 11px / 16px | `0.09em`, uppercase, weight 700 | Section eyebrows ("Your desk", "Workbook session", "For parents") |
| `--text-xs` | 12px / 18px | `0` | Meta, timestamps, helper text |
| `--text-sm` | 13px / 20px | `0` | Buttons, labels, dense UI |
| `--text-base` | 15px / 24px | `0` | Default body and problem text |
| `--text-md` | 17px / 26px | `0` | Lead paragraph under an H1 |
| `--text-lg` | 20px / 28px | `-0.01em` | H3, card titles |
| `--text-xl` | 24px / 32px | `-0.015em` | H2 |
| `--text-2xl` | 30px / 38px | `-0.02em` | Page H1 on product pages |
| `--text-3xl` | 38px / 44px | `-0.022em` | Marketing H1, mobile |
| `--text-4xl` | 48px / 52px | `-0.025em` | Marketing H1, desktop |

### 2.3 Weight and family assignment

| Element | Family | Weight |
| --- | --- | --- |
| H1, H2, H3, card titles | Literata | 600 |
| Numbers inside headings | Literata | 600 |
| Body, paragraphs | IBM Plex Sans | 400 |
| Labels, buttons, badges, nav | IBM Plex Sans | 600 |
| Eyebrows | IBM Plex Sans | 700 |
| PIN inputs, twin answer input, revealed answer value, progress counters like "1 of 3 unlocked" and "0/2 solved" | IBM Plex Mono | 600 |

The mono assignment matters. `webapp/app/signup/page.tsx` currently fakes PIN spacing with `tracking-[0.4em]` on a proportional sans, and `components/ParentGate.tsx` does the same with `tracking-[0.35em]`. With IBM Plex Mono you can drop the tracking hacks to `0.25em` and the digit boxes will actually align.

Do **not** apply mono to KaTeX output. KaTeX ships its own math fonts and overriding them will make the math look broken.

---

## 3. Button system

Define these once in `webapp/app/globals.css`. Every button, link-button, and CTA in the app uses one of exactly four classes. Nothing gets ad-hoc inline button styling.

There are currently three places with hand-rolled inline button styles that must be migrated to these classes:
- `components/ParentGate.tsx` lines 53 to 60 (Unlock) and 81 to 87 (Go): `className="inline-flex items-center gap-1.5 rounded-[10px] px-3.5 py-2.5 font-bold text-white"` with `style={{ background: "var(--color-lock)" }}`.
- `components/TwinWidget.tsx` lines 72 to 79 (Check): `className="rounded-[10px] px-3.5 py-2 font-bold"` with inline accent style.
- `components/chat/HistorySidebar.tsx` lines 84 to 89 (New chat): a fully inline Tailwind button.

### 3.1 Shared base

All four classes share:

```css
.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  font-family: var(--font-sans);
  font-weight: 600;
  font-size: 14px;
  line-height: 20px;
  border-radius: var(--radius-md); /* 12px */
  border: 1px solid transparent;
  cursor: pointer;
  white-space: nowrap;
  transition: background-color 120ms ease, border-color 120ms ease,
              color 120ms ease, transform 100ms ease;
}
.btn:focus-visible {
  outline: 2px solid var(--color-primary-500);
  outline-offset: 2px;
}
@media (prefers-reduced-motion: reduce) {
  .btn { transition: none; }
  .btn:active { transform: none; }
}
```

### 3.2 Size variants

| Class | Padding | Font size | Height | Use |
| --- | --- | --- | --- | --- |
| `.btn-sm` | `8px 14px` | 13px | 36px | Header actions, composer buttons, inline actions |
| `.btn-md` (default) | `11px 18px` | 14px | 42px | Form submits, in-card actions |
| `.btn-lg` | `14px 24px` | 15px | 48px | Landing and for-parents hero CTAs |

### 3.3 `.btn-primary`

The main teal action. One per surface. Used for: Start learning, Create account, Sign in (the form submit), Show next hint, Send / Coach this, New chat.

| State | Background | Text | Border | Extra |
| --- | --- | --- | --- | --- |
| Default | `#12726B` | `#FFFFFF` | transparent | |
| Hover | `#0E5F59` | `#FFFFFF` | transparent | |
| Active | `#0A4B47` | `#FFFFFF` | transparent | `transform: translateY(1px)` |
| Focus visible | `#12726B` | `#FFFFFF` | transparent | 2px `#12726B` outline, 2px offset |
| Disabled | `#C7D2CF` | `#7A8582` | transparent | `cursor: not-allowed`, no hover, no transform |

### 3.4 `.btn-secondary`

**This class is the fix for the unstyled "Sign in" button on the landing, login, and signup pages.** Today it is `.btn-ghost`, which is a white rectangle with a `#d5dcd8` hairline and black text, which is visually indistinguishable from an unstyled browser button.

The fix is a tinted outline button that is unmistakably part of the teal system:

| State | Background | Text | Border |
| --- | --- | --- | --- |
| Default | `#FFFFFF` | `#0A4B47` | `1.5px solid #9FCDC7` |
| Hover | `#E8F3F1` | `#0A4B47` | `1.5px solid #2E8C84` |
| Active | `#CBE4E0` | `#06302E` | `1.5px solid #12726B`, `transform: translateY(1px)` |
| Focus visible | `#FFFFFF` | `#0A4B47` | `1.5px solid #9FCDC7`, plus 2px outline |
| Disabled | `#FAF8F2` | `#A8AFAB` | `1.5px solid #E4DED2` |
| `[aria-pressed="true"]` | `#12726B` | `#FFFFFF` | `1.5px solid #12726B` |

The three changes that kill the "never styled" read are: the border is teal-tinted rather than grey, the border is 1.5px rather than 1px so it holds its own next to a 42px filled button, and the label text is dark teal rather than black.

The `aria-pressed` row matters for `components/chat/Composer.tsx` line 177, where the Coach toggle already sets `aria-pressed={coachMode}`. Today the pressed state is a faint tint. It should become a fully filled teal button so "Coach mode is on" is unmissable.

### 3.5 `.btn-quiet`

A borderless neutral button for tertiary actions where a border would add noise: Back to chat, Remove, Lock again, sidebar rename and delete icon buttons.

| State | Background | Text |
| --- | --- | --- |
| Default | transparent | `#5B635F` |
| Hover | `#F4F1EA` | `#1B2321` |
| Active | `#E9E4D8` | `#1B2321` |
| Disabled | transparent | `#A8AFAB` |

### 3.6 `.btn-solution`

Identical geometry to `.btn-primary` but on the plum ramp. Used only for the PIN and solution layer: Unlock, Go, and the primary CTA on `/for-parents`.

| State | Background | Text |
| --- | --- | --- |
| Default | `#7B3F91` | `#FFFFFF` |
| Hover | `#67337A` | `#FFFFFF` |
| Active | `#522863` | `#FFFFFF`, `transform: translateY(1px)` |
| Disabled | `#C7D2CF` | `#7A8582` |

### 3.7 `.link-text`

For inline text links inside prose: "Sign in", "Create an account", "See how CEAL works", "Why we do this".

```css
.link-text {
  color: var(--color-primary-600);
  font-weight: 600;
  text-decoration: underline;
  text-decoration-thickness: 1.5px;
  text-underline-offset: 3px;
  text-decoration-color: color-mix(in srgb, var(--color-primary-600) 35%, transparent);
  border-radius: 3px;
  transition: color 120ms ease, text-decoration-color 120ms ease;
}
.link-text:hover {
  color: var(--color-primary-700);
  text-decoration-color: currentColor;
}
.link-text:focus-visible {
  outline: 2px solid var(--color-primary-500);
  outline-offset: 2px;
}
```

Links inside body copy must stay underlined by default for accessibility. The current pattern of `font-semibold text-[var(--accent)]` with no underline (used in `app/page.tsx` line 39, `app/login/page.tsx` lines 59 and 65, `app/signup/page.tsx` line 179) relies on colour alone to signal a link, which fails WCAG 1.4.1.

### 3.8 Migration table

| File and location | Current | Becomes |
| --- | --- | --- |
| `components/AppShell.tsx` line 29 | `btn-ghost px-4 py-2 text-sm` | `btn btn-secondary btn-sm` |
| `app/page.tsx` line 28 | `btn-accent text-[15px]` | `btn btn-primary btn-lg` |
| `app/page.tsx` line 31 | `btn-ghost text-[15px]` | `btn btn-secondary btn-lg` |
| `app/page.tsx` line 39 | `font-semibold text-[var(--accent)]` | `link-text` |
| `app/login/page.tsx` line 54 | `btn-accent mt-2` | `btn btn-primary btn-md mt-2 w-full` |
| `app/login/page.tsx` lines 59, 65 | `font-semibold text-[var(--accent)]` | `link-text` |
| `app/signup/page.tsx` line 173 | `btn-accent mt-2` | `btn btn-primary btn-md mt-2 w-full` |
| `app/signup/page.tsx` line 124 | `font-semibold text-[var(--color-lock)] underline` | `link-text link-text--solution` |
| `app/signup/page.tsx` line 179 | `font-semibold text-[var(--accent)]` | `link-text` |
| `app/for-parents/page.tsx` line 76 | `btn-accent` | `btn btn-solution btn-lg` |
| `app/for-parents/page.tsx` line 79 | `btn-ghost` | `btn btn-secondary btn-lg` |
| `components/HintList.tsx` line 73 | `btn-accent inline-flex items-center gap-2` | `btn btn-primary btn-md` |
| `components/TwinWidget.tsx` line 73 | inline styles | `btn btn-secondary btn-md` |
| `components/ParentGate.tsx` line 54 | inline styles | `btn btn-solution btn-md` |
| `components/ParentGate.tsx` line 82 | inline styles | `btn btn-solution btn-md` |
| `components/ParentGate.tsx` line 151 | `text-xs font-semibold ... underline` | `btn btn-quiet btn-sm` |
| `components/chat/Composer.tsx` lines 166, 176 | `btn-ghost inline-flex ... px-3 py-2 text-sm` | `btn btn-secondary btn-sm` |
| `components/chat/Composer.tsx` line 188 | `btn-accent px-4 py-2 text-sm` | `btn btn-primary btn-sm` |
| `components/chat/Composer.tsx` line 84 | inline underline button | `btn btn-quiet btn-sm` |
| `components/chat/Composer.tsx` line 113 | inline underline button | `btn btn-quiet btn-sm` |
| `components/chat/HistorySidebar.tsx` line 85 | fully inline | `btn btn-primary btn-md w-full` |

Add `link-text--solution` as a plum variant of `.link-text` for links inside the PIN card.

Once every call site is migrated, delete `.btn-accent` and `.btn-ghost` from `globals.css`.

### 3.9 One more fix while you are in the header

`webapp/app/login/page.tsx` renders `AuthLayout`, which renders `AppShell`, which renders `SiteHeader` with its default right slot: a "Sign in" button. **So the sign-in page shows a "Sign in" button in its own header.** Make the header action context-aware:

| Route | Header right slot |
| --- | --- |
| `/` | `.btn-secondary` "Sign in" plus `.btn-primary` "Start learning" |
| `/for-parents` | `.btn-secondary` "Sign in" plus `.btn-solution` "Create an account" |
| `/login` | `.btn-secondary` "Create an account" |
| `/signup` | `.btn-secondary` "Sign in" |
| `/chat` | The account menu from section 5 |

`SiteHeader` already accepts a `right?: React.ReactNode` prop, so pass it explicitly from each page instead of relying on the default. Then remove the default entirely so no future page can accidentally inherit the wrong action.

---

## 4. Card system

Two tiers. Every card in the app is one of them. The point is that a reader can tell at a glance whether they are looking at marketing prose or at a live thing they can interact with.

### 4.1 Tier 1: Editorial

For marketing and static content. **Flat, no fill, no shadow.** It reads like a printed page, not a UI panel. Distinguishing signature: a 2px top rule.

```css
.card-editorial {
  background: transparent;
  border: 0;
  border-top: 2px solid var(--color-line-strong);
  border-radius: 0;
  box-shadow: none;
  padding: var(--space-4) 0 0;
}
.card-editorial h3 {
  font-family: var(--font-serif);
  font-weight: 600;
  font-size: 20px;
  line-height: 28px;
  letter-spacing: -0.01em;
  color: var(--color-ink);
}
.card-editorial p {
  margin-top: var(--space-2);
  font-size: 15px;
  line-height: 24px;
  color: var(--color-ink-muted);
}
.card-editorial--accent { border-top-color: var(--color-primary-500); }
.card-editorial--solution { border-top-color: var(--color-secondary-500); }
```

**Apply to:**
- `app/page.tsx`, the four `How` items (lines 89 to 112). They are currently bare `<div>`s with no card treatment at all, so this is a net upgrade. Give the fourth one ("PIN unlock") `card-editorial--solution` so the colour system reads even in the marketing strip.
- `app/for-parents/page.tsx`, the two `<section>` columns (lines 23 to 49). They currently have no card treatment.
- `app/for-parents/page.tsx`, the "How the PIN works" box (line 52). It currently uses `rounded-[16px] border border-[var(--color-line)] bg-white p-6 sm:p-8`, which makes a static marketing explainer look exactly like a live session card. Convert it to `.card-editorial .card-editorial--solution`.

### 4.2 Tier 2: Instrument

For live product surfaces the user acts on. **White fill, raised shadow, and a 3px coloured spine along the top edge** that identifies which semantic layer the surface belongs to.

```css
.card-instrument {
  background: var(--color-surface);
  border: 1px solid var(--color-line);
  border-top: 3px solid var(--color-primary-500);
  border-radius: var(--radius-lg); /* 16px */
  box-shadow: var(--shadow-raised);
  overflow: hidden;
}
.card-instrument--solution { border-top-color: var(--color-secondary-500); }
.card-instrument--quiet {
  border-top: 1px solid var(--color-line);
  box-shadow: none;
  background: rgba(255, 255, 255, 0.88);
}
```

The 3px spine is the signature. It is what makes a CEAL product card recognisable rather than a default rounded white box, and it costs one line of CSS.

**Apply to:**
- `components/SessionCard.tsx` line 25: `.ceal-card` becomes `.card-instrument`. Keep the existing dashed rule under `.ceal-hd`, it is a genuinely good workbook detail.
- `components/HeroPreview.tsx` line 11: `.card-instrument`. This is a mock of a product surface, so it correctly gets the product treatment even on the marketing page.
- `components/chat/Composer.tsx` line 75: `.composer-bar` gains `--shadow-float` (it is the floating input, it should sit above everything) and keeps a 1px top border rather than a spine.
- `components/chat/ChatEmptyState.tsx` line 74: `.desk-tile` becomes `.card-instrument--quiet` plus `.desk-tile` for the hover behaviour. On hover, the top border animates from `1px solid --color-line` to `3px solid --color-primary-500`, which previews the spine and makes the tile feel like it becomes a session.

### 4.3 Sub-surfaces inside an instrument card

These are not cards, they are regions. Keep them visually subordinate.

| Region | Class | Treatment |
| --- | --- | --- |
| Unlocked hint | `.ceal-hint` | `--surface-sunken` fill, no border, 12px radius |
| Locked hint | `.ceal-hint-locked` | Keep the current diagonal-hatch treatment. It works. Only change the copy per section 8 and swap the hardcoded greys for `--paper-deep` and `--line-strong`. |
| Practice twin | `.ceal-twin` | `--surface-sunken` fill, 1px `--line` border, 12px radius |
| Misconception | `.ceal-diag` | `--warn-soft` fill, `--warn` at 22% border |
| PIN gate | `.ceal-parent` | `--secondary-50` fill, 1px `--secondary-500` at 22% top border |

---

## 5. Header and account menu

This is the highest-visibility fix in the document. The chat header is on every logged-in screen.

### 5.1 Current state

`webapp/app/chat/page.tsx` lines 327 to 342 render the account area as two loose text nodes:

```tsx
<div className="flex items-center gap-4">
  {name && (
    <span className="hidden text-sm text-[var(--color-muted)] sm:inline">
      Hi, {name}
    </span>
  )}
  <button
    className="text-sm font-semibold text-[var(--accent)]"
    onClick={async () => { await signOut(); window.location.assign("/"); }}
  >
    Sign out
  </button>
</div>
```

No shape, no hover state, no containment, no focus ring. It reads as placeholder text.

### 5.2 New component: `webapp/components/Avatar.tsx`

```tsx
export function Avatar({
  name,
  size = 28,
}: { name?: string | null; size?: 24 | 28 | 32 | 40 }) { ... }
```

| Property | Value |
| --- | --- |
| Shape | Perfect circle, `border-radius: 999px` |
| Background | `--color-primary-500` |
| Text colour | `#FFFFFF` |
| Font | IBM Plex Sans 600 |
| Font size | `Math.round(size * 0.46)`, so 13px at 28px |
| Content | First character of `name`, uppercased, via `Array.from(name)[0]` so multi-byte characters do not split. Fallback when `name` is empty or null: render the CEAL radical glyph as an inline SVG, not the character `?`. |
| Accessibility | `aria-hidden="true"` when a visible name label sits next to it, otherwise `role="img"` with `aria-label={name}` |

### 5.3 New component: `webapp/components/AccountMenu.tsx`

A client component. Reads `profile` and `signOut` from `useAuth()` in `webapp/lib/auth.tsx` (the shape is already `profile?.display_name` and `profile?.grade`, as used today in `chat/page.tsx` lines 85 to 86).

**Trigger button:**

| Property | Value |
| --- | --- |
| Element | `<button aria-haspopup="menu" aria-expanded={open}>` |
| Height | 36px |
| Padding | `4px 10px 4px 4px` (tight on the avatar side) |
| Gap | 8px |
| Radius | `999px` |
| Background | `#FFFFFF` |
| Border | `1px solid #DFD8C9` |
| Contents | `<Avatar size={28} />`, then the display name at 13px weight 500 colour `--ink` (hidden below the `sm` breakpoint), then a 14px chevron in `--ink-faint` that rotates 180 degrees when open |
| Hover | background `#FAF8F2`, border `#9FCDC7` |
| Open | background `#E8F3F1`, border `#12726B` |
| Focus visible | 2px `#12726B` outline, 2px offset |

**Dropdown panel:**

| Property | Value |
| --- | --- |
| Width | 224px |
| Position | Absolute, anchored to the right edge of the trigger, 8px below it, `z-index: 50` |
| Background | `#FFFFFF` |
| Border | `1px solid #DFD8C9` |
| Radius | `12px` |
| Shadow | `--shadow-float` |
| Padding | `6px` |
| Entry animation | fade plus 4px upward translate over 120ms, suppressed under `prefers-reduced-motion` |

**Panel contents, top to bottom:**

1. Identity block. Padding `10px 10px 12px`. Display name at 14px weight 600 colour `--ink`. Below it, `Grade {profile.grade}` at 12px colour `--ink-muted`. Bottom border `1px solid --line`, 6px margin below.
2. Menu item: "For parents", links to `/for-parents`.
3. Menu item: "Sign out". Calls the existing `signOut()` then `window.location.assign("/")`, exactly as today. Text `--ink` by default, and on hover the background becomes `--warn-soft` and the text becomes `--warn`.

**Menu item spec:** `role="menuitem"`, full width, height 36px, radius 8px, padding `0 10px`, font 13px weight 500, hover background `--surface-sunken`, focus visible ring as above.

**Behaviour requirements:**

- Close on `Escape` and return focus to the trigger.
- Close on click outside (use a `pointerdown` listener on `document`, remove it on unmount).
- Close on route change.
- Arrow keys move focus between menu items. `Home` and `End` jump to first and last.
- Trigger has `aria-controls` pointing at the panel `id`.

### 5.4 Wire it up

In `webapp/app/chat/page.tsx`, replace lines 327 to 342 with `<AccountMenu />`. Delete the local `signOut` call site, since it moves into the component.

### 5.5 Unify the two headers

There are currently two separate header implementations: `SiteHeader` in `components/AppShell.tsx` (marketing and auth pages) and an inline `<header>` in `app/chat/page.tsx` lines 312 to 344. They have different background alphas (`0.88` versus `0.92`) and different padding.

Extract a single `components/SiteHeader.tsx` with this contract:

```tsx
export function SiteHeader({
  right,
  left,
  width = "page",     // "page" = max-w-[1120px], "thread" = max-w-3xl
}: { right: React.ReactNode; left?: React.ReactNode; width?: "page" | "thread" })
```

| Property | Value |
| --- | --- |
| Height | 60px |
| Background | `rgba(244, 241, 234, 0.85)` with `backdrop-filter: blur(12px)` |
| Bottom border | `1px solid #DFD8C9` |
| Position | `sticky`, `top: 0`, `z-index: 30` |
| Brand lockup | `<Mascot size={32} pose="idle" />` plus "CEAL" in Literata 600 at 20px, wrapped in a `Link href="/"` |

The chat page passes `left={<MobileMenuButton />}` for the existing hamburger and `width="thread"` to match the 3xl thread column. Marketing pages pass `width="page"`.

---

## 6. Math rendering

### 6.1 The problem

The coaching session displays the literal text `50^\circ` and `60^\circ` on screen instead of `50°` and `60°`.

### 6.2 Root cause, and the backend question answered

**This does not require any backend change. The backend never sends LaTeX.** This was traced end to end and confirmed:

- `services/session/prompts/system.txt` line 12 instructs: `Always reply with STRICT, compact JSON only, no markdown, no extra text.` The hint and twin prompts in `services/session/prompts/hints.txt` and `twins.txt` are plain English with no LaTeX instruction.
- `services/rag/corpus/playbooks.yaml` writes angles as the plain word "degrees", for example `angles in a triangle sum to 180 degrees`.
- `services/rag/app/textnorm.py` converts the `°` glyph to the word `" degrees "`, and that conversion is used only for classification and embedding, never for display.
- `services/vision/app/ocr.py` line 158 joins Tesseract word tokens with spaces and performs no LaTeX conversion.
- The only file in the entire repository containing the string `\circ` is `webapp/components/MathText.tsx`.

**The LaTeX is manufactured in the browser.** `webapp/components/MathText.tsx` line 12 unconditionally rewrites every `°` in the raw string to `^\circ` *before* deciding which parts of the string are math:

```tsx
const text = (raw || "")
  .replace(/\u00b0/g, "^\\circ")
  ...
```

Then the auto-detect regex on lines 35 to 36 only matches numbers joined by an operator (`+ - × ÷ = * /`). The phrase `50^\circ and 60^\circ` has no operator between the numbers, so the regex does not match, the fragment falls through to the plain-text branch on line 78, gets HTML-escaped, and is printed verbatim.

The likely trigger is the first starter tile in `webapp/components/chat/ChatEmptyState.tsx` line 16: `"In a triangle two angles are 50° and 60°. Find the third."`

### 6.3 Library decision

**Use KaTeX.** It is already installed (`katex@^0.18.1` in `webapp/package.json`) and its stylesheet is already imported at `webapp/app/globals.css` line 2. It renders synchronously, which matters because these strings appear inside a streaming chat thread and MathJax's asynchronous typesetting would cause visible layout shift on every message. Do not add MathJax. Do not add `react-katex`, `remark-math`, or `rehype-katex`; the direct `katex.renderToString` call already in use is the right integration and adding a markdown pipeline would be a much larger change than the bug warrants.

### 6.4 The fix

Rewrite `toLatexFragments` in `webapp/components/MathText.tsx`. Three rules, in priority order.

**Rule 1: never mutate the raw string before classification.** Tokenise the original text with its Unicode symbols intact. Convert Unicode to LaTeX only inside a fragment that has already been classified as math. This single change fixes the reported bug.

**Rule 2: on any failure, fall back to the original Unicode substring, never to LaTeX source.** The current `renderMath` catch block on line 62 does `return tex`, which returns the LaTeX. That is precisely the failure mode being observed. It must return the escaped original text instead. Carry the original substring alongside the converted one through the whole pipeline so this fallback is always available.

**Rule 3: never silently drop or approximate a symbol.** Do not strip `\circ`. Do not replace a degree sign with the letter `o`. Do not remove a symbol you cannot render. A degree sign is a unit, not decoration, and a silently wrong math statement is worse than an ugly one. If a fragment cannot be rendered, print the original Unicode text.

**Fragment matcher.** Run one alternation over the original text and treat each match as a math atom:

| Pattern | Example input | LaTeX conversion |
| --- | --- | --- |
| Number with degree | `50°` | `50^{\circ}` |
| Number with percent | `20%` | `20\%` |
| Angle reference | `∠ABC` | `\angle ABC` |
| Triangle reference | `△ABC` or `ΔABC` | `\triangle ABC` |
| Square root | `√144` | `\sqrt{144}` |
| Numeric fraction | `3/4` | `\frac{3}{4}` (only when both sides are digits) |
| Operator chain | `12 × 4`, `x + 5 = 12` | replace `×` with `\times`, `÷` with `\div` |
| Simple assignment | `x = 12` | as written |

**Dollar-sign guard.** The current code on lines 20 to 32 treats any `$...$` pair as math. The sentence `The book costs $5 and the pen costs $3` currently gets `5 and the pen costs ` rendered as math. Only treat a `$...$` span as math if its contents contain a backslash, a caret, or an underscore. Otherwise it is currency and stays plain text.

**KaTeX options:** keep `throwOnError: false` and `strict: "ignore"`. Keep the default `output` so MathML is emitted alongside HTML for screen readers. Do not set `output: "html"`.

**Refactor for testability:** export the pure function `toFragments(raw: string): Fragment[]` so it can be unit tested without React.

### 6.5 Extend coverage to text that is currently not rendered

`MathText` is applied in six places today. Three surfaces that can contain math are missing it:

| File and line | Field | Action |
| --- | --- | --- |
| `components/SessionCard.tsx` line 49 | `diag.misconception` | Wrap in `<MathText>` |
| `components/ParentGate.tsx` line 133 | `session.concept_summary` | Wrap in `<MathText>` |
| `components/ParentGate.tsx` line 144 | `session.teaching_notes` | Wrap in `<MathText>` |
| `components/chat/MessageList.tsx` line 23 | user bubble `m.text` | Wrap in `<MathText>`, otherwise the student's own typed `50°` renders differently from the same text echoed back in the session card |

Already correct and unchanged: `SessionCard.tsx` line 39 (`problem_text`), `HintList.tsx` line 44 (`h.text`), `TwinWidget.tsx` line 55 (`twin.problem_text`), `ParentGate.tsx` line 114 (`parent_answer`), `ParentGate.tsx` line 123 (`solution_steps`).

### 6.6 Acceptance tests

Every one of these must render correctly, and **no output may ever contain a visible backslash**.

| Input | Expected on screen |
| --- | --- |
| `In a triangle two angles are 50° and 60°. Find the third.` | `50°` and `60°` as typeset degrees |
| `What is 20% of 80?` | `20%` typeset, `80` plain |
| `Angle ∠ABC = 45°` | `∠ABC = 45°` typeset |
| `Find the area of △ABC` | `△ABC` typeset |
| `√144 is what?` | `√144` typeset |
| `3/4 of 20 is what?` | `3/4` as a fraction |
| `12 × 4 = 48` | `12 × 4 = 48` typeset |
| `The book costs $5 and the pen costs $3` | Plain text. Nothing typeset. No math. |
| `Solve for x: x + 5 = 12` | `x + 5 = 12` typeset |
| `The angle is 50\circ` (malformed input) | Prints the original characters. Never blank, never partially dropped. |

---

## 7. Mascot and character brief

### 7.1 Current state

`webapp/components/Mascot.tsx` is a single inline SVG on a `200 x 200` viewBox with a `pose` prop accepting `idle`, `think`, `cheer`, `nudge`, `wave`. The body is a perfectly symmetrical `120 x 120` rounded rectangle with `rx="28"`, filled with a vertical gradient from `--accent` to `--accent-deep`. The face is two identical `r="8.5"` white circles with `r="3.8"` pupils plus a stroked mouth path. Limbs are four bare `stroke-width="5"` lines with round caps and no hands or feet. A radical glyph sits at the top right.

The problem is that this silhouette is the default "app icon with a face" shape. Changing its fill from indigo to teal did not change that. The read is generic because of the geometry, not the colour.

### 7.2 Character brief

**Name:** Rad. **Concept:** a slate tablet that studies alongside you. Rad is competent and a little dry, not bubbly. He is a peer at a desk, not a mascot at a birthday party. He never celebrates something the student has not actually done.

**Silhouette changes, in descending order of impact per unit of effort:**

1. **Break the symmetry.** Replace the `rx="28"` uniform rounded rectangle with per-corner radii: top-left 26, bottom-left 26, bottom-right 26, and a **top-right corner cut on a straight 45 degree chamfer of 22 units**, like a folded page corner. Draw a 2px inner line across the chamfer at 30 percent white so it reads as a fold rather than a mistake. This one change removes most of the placeholder read.
2. **Give him hands and feet.** The four limb strokes currently just stop. Terminate each arm with a filled circle of `r="6"` in `--primary-900` and each leg with an ellipse `rx="9" ry="5.5"` in `--primary-900`. Limbs with terminations read as a character; limbs without them read as an unfinished sketch.
3. **Asymmetric eyes.** Left eye stays `r="8.5"`, right eye becomes `r="7.5"` and shifts 1 unit down. Perfectly matched eyes read as a logo, slightly mismatched eyes read as alive.
4. **Add a bezel.** Inset the body by 7 units and stroke that inset path with `--primary-900` at 55 percent opacity and `stroke-width="2"`. This turns a flat blob into an object with a screen.
5. **Relocate the radical glyph.** Move it from the floating top-right position to the lower-left of the body face, drawn in white at 22 percent opacity with `stroke-width="3"`, so it reads as engraved into the slate rather than stuck on as a sticker.
6. **Add a bust variant for small sizes.** Below 40px the current component still renders full stick limbs, which is why the 32px and 34px header instances look like a blob. When `size < 40`, render head and shoulders only on a `120 x 120` viewBox: body, bezel, face, chamfer. No limbs, no ground shadow.

### 7.3 Pose and expression states

Each pose maps to a real application state. Do not invent decorative poses.

| Pose | Triggered by | Expression |
| --- | --- | --- |
| `idle` | Header brand lockup at 32px, always the bust variant | Pupils centred, faint closed smile, no brow |
| `think` | `components/chat/CoachStatus.tsx` is mounted, and the `AuthLayout` aside | Pupils up and left, left brow raised, mouth a short flat line, right hand raised to the chin, three ascending dots at the upper right |
| `nudge` | `session.diagnosis.detected` is true in `SessionCard.tsx` | Whole body rotated `-4deg`, right arm extended pointing down and right toward the hint list, right brow lowered, asymmetric half-smile |
| `cheer` | Every practice twin solved, that is `solved.size >= twinCount && twinCount > 0` in `SessionCard.tsx` | Both arms up and out, open mouth, both eyes as upward arcs, three short confetti ticks in `--secondary-500` |
| `wave` | `ChatEmptyState.tsx` and `HeroPreview.tsx` | Right arm raised mid-wave, open smile, pupils toward the viewer |
| `stuck` (new) | A twin answer is wrong (`feedback.kind === "wrong"` in `TwinWidget.tsx`) and on the refusal bubble | Mouth a flat line angled 3 degrees down at the right, pupils down and right, left hand raised to the back of the head. Sympathetic, never disappointed. |
| `locked` (new) | `components/ParentGate.tsx` while the gate is closed | Body gradient swaps from the primary ramp to `--secondary-500` to `--secondary-700`, neutral closed mouth, pupils centred, holding a small key in the right hand. This is the character participating in the colour semantics from section 1.1. |

### 7.4 Motion

Add an optional `animate?: boolean` prop, defaulting to `false`.

- `idle` with `animate`: blink by scaling both eye groups to `scaleY(0.1)` for 90ms on a randomised 4 to 7 second interval.
- `cheer`: a single bounce, `translateY(0, -6px, 0)` over 420ms with `cubic-bezier(0.22, 1, 0.36, 1)`, played once on mount.
- Wrap every animation in `@media (prefers-reduced-motion: no-preference)`.

### 7.5 Minimum viable subset

If the full pass does not fit the budget, ship items 1, 2, 3, and 6 from section 7.2 plus the `stuck` and `locked` poses. That subset alone resolves the "generic smiley square" read. Items 4 and 5 are refinement.

---

## 8. Copy pass

Two categories. Both are exhaustive against the current codebase. Line numbers are as of the current state of each file; if a line has shifted, match on the quoted string.

**Notation:** this document deliberately contains no em dash characters, so the token `\u2014` is written wherever the current code contains a literal em dash (Unicode U+2014). When matching a string in the codebase, substitute the real character for that token.

### 8.1 Every em dash in user-facing text

| # | File | Line | Current text | Replacement |
| --- | --- | --- | --- | --- |
| 1 | `app/layout.tsx` | 19 | `CEAL \u2014 Can't Escape Actual Learning` | `CEAL: Can't Escape Actual Learning` |
| 2 | `app/page.tsx` | 68 | `Three progressive nudges \u2014 revealed one at a time.` | `Three progressive nudges, revealed one at a time.` |
| 3 | `app/login/page.tsx` | 77 | `Pick up where you left off \u2014 hints when you're stuck, answers stay with a grown-up.` | `Pick up where you left off. Hints when you're stuck, full answers behind the parent PIN.` |
| 4 | `app/signup/page.tsx` | 54 | `Student account first. Then set the grown-up code that unlocks solutions \u2014 that's the trust piece.` | `Student account first. Then set the parent PIN that unlocks full solutions. That is the trust piece.` |
| 5 | `app/for-parents/page.tsx` | 31 | `Progressive hints, one at a time \u2014 never the final answer` | `Progressive hints, one at a time. Never the final answer.` |
| 6 | `app/chat/page.tsx` | 281 | `Chat hiccup \u2014 try again.` | `Chat hiccup. Try again.` |
| 7 | `app/api/chat/route.ts` | 49 | `I'd love to chat about that \u2014 but Ollama Cloud isn't configured yet.` | `I'd love to chat about that, but Ollama Cloud isn't configured yet.` |
| 8 | `app/api/chat/route.ts` | 86 | `I blanked for a second \u2014 try asking again?` | `I blanked for a second. Try asking again?` |
| 9 | `components/AuthLayout.tsx` | 32 | `Hints and practice \u2014 never the answer.` | `Hints and practice, never the answer.` |
| 10 | `components/chat/Composer.tsx` | 108 | `Printed worksheets work best \u2014 add what you tried below` | `Printed worksheets work best. Add what you tried below.` |
| 11 | `components/chat/ChatEmptyState.tsx` | 25 | `Attach a printed page \u2014 then tell us what you tried.` | `Attach a printed page, then tell us what you tried.` |
| 12 | `components/chat/ChatEmptyState.tsx` | 61 | `Pick a lane \u2014 or type below and hit <b>Coach</b>.` | `Pick a lane, or type below and hit <b>Coach</b>.` |
| 13 | `components/chat/ChatEmptyState.tsx` | 78 | `I have a worksheet photo ready \u2014 coach me through it.` | `I have a worksheet photo ready. Coach me through it.` |
| 14 | `components/SessionCard.tsx` | 51 | `Hint {n} is tailored to this \u2014 no spoilers.` | `Hint {n} is tailored to this. No spoilers.` |
| 15 | `components/ParentGate.tsx` | 48 | `Final answer + worked solution \u2014 locked so kids keep practicing` | `Final answer and worked solution. Locked so practice comes first.` |
| 16 | `components/TwinWidget.tsx` | 32 | `Nailed it \u2014 the method stuck.` | `Nailed it. The method stuck.` |
| 17 | `components/TwinWidget.tsx` | 37 | `Not quite \u2014 peek at the hints and try the same moves.` | `Not quite. Check the hints and try the same moves.` |
| 18 | `components/HintList.tsx` | 62 | `" \u2014 no skipping to the answer"` (concatenated onto line 61) | `". No skipping ahead."` so the full string reads `Unlocks after you try Hint 1. No skipping ahead.` |
| 19 | `components/HintList.tsx` | 80 | `Can't escape actual learning \u2014 try the method before the next nudge.` | `Can't escape actual learning. Try the method before the next nudge.` |

Items 7 and 8 are user-visible strings that happen to live inside Next.js route handlers under `webapp/app/api/`. These are the frontend's own route handlers, not a backend service. Change the string literals only. Do not touch any logic in those files.

### 8.2 Every em dash in comments and non-rendered text

Lower priority, but the character should not survive anywhere in the repo's frontend. Replace with a comma, colon, or period.

| File | Lines |
| --- | --- |
| `app/globals.css` | 5, 71, 159 |
| `app/page.tsx` | 11, 51 |
| `app/signup/page.tsx` | 99 |
| `app/api/coach/route.ts` | 47 (comment), 50 (console.warn text) |
| `components/HeroPreview.tsx` | 4 |
| `components/Badges.tsx` | 4 |
| `components/Mascot.tsx` | 1 |
| `components/Icons.tsx` | 1 |
| `lib/mockSession.ts` | 3 |
| `lib/pin.ts` | 3 |

### 8.3 Every "grown-up" and "Parents only" instance

| # | File | Line | Current text | Replacement |
| --- | --- | --- | --- | --- |
| 1 | `app/layout.tsx` | 21 | `A math coach for grades 5-9. Progressive hints and practice, with the final answer kept parent-only.` | `A math coach for grades 5 to 9. Progressive hints and practice, with the final answer behind a parent PIN.` |
| 2 | `app/page.tsx` | 24 to 25 | `Progressive hints and twin practice for grades 5–9. The final answer stays behind a grown-up PIN.` | `Progressive hints and twin practice for grades 5 to 9. The final answer stays behind a parent PIN.` |
| 3 | `app/page.tsx` | 57 | `Ask. Get nudged. Prove it. Grown-ups unlock.` | `Ask. Get nudged. Prove it. The PIN unlocks.` |
| 4 | `app/page.tsx` | 77 | `Parent unlock` (How card title) | `PIN unlock` |
| 5 | `app/login/page.tsx` | 77 | `...answers stay with a grown-up.` | Covered by item 3 in section 8.1. |
| 6 | `app/signup/page.tsx` | 27 | `The parent code must be exactly 4 digits.` | `The parent PIN must be exactly 4 digits.` |
| 7 | `app/signup/page.tsx` | 31 | `The two parent codes don't match.` | `The two PINs don't match.` |
| 8 | `app/signup/page.tsx` | 54 | `...set the grown-up code that unlocks solutions...` | Covered by item 4 in section 8.1. |
| 9 | `app/signup/page.tsx` | 117 | `Grown-up code (required)` | `Parent PIN (required)` |
| 10 | `app/signup/page.tsx` | 120 to 121 | `This 4-digit PIN is the only way to reveal the final answer and worked solution. Kids never see it.` | `This 4-digit PIN is the only way to reveal the final answer and worked solution. Students never see it.` |
| 11 | `app/for-parents/page.tsx` | 65 to 69 | `You set a 4-digit grown-up code when creating the account. It unlocks the "Parents only" panel in a coaching session. Phase 1 verifies the PIN in the browser; a stronger server gate comes later. The point is simple: stop the "just tell me the answer" loop while still supporting the family.` | `You set a 4-digit PIN when you create the account. It unlocks the full solution panel inside a coaching session. Right now the PIN is checked in the browser and a server-side check is coming. The point is simple: stop the "just tell me the answer" loop while still supporting your child.` |
| 12 | `app/chat/page.tsx` | 365 | `Send = chat · Coach / photo = hints desk · answers stay parent-locked` | `Send = chat · Coach or photo = hints desk · full answers need the PIN` |
| 13 | `components/AppShell.tsx` | 70 | `Hints for kids. Answers for grown-ups.` | `Hints for students. Full solutions need the PIN.` |
| 14 | `components/AuthLayout.tsx` | 35 to 36 | `Kids work the method. Grown-ups keep a 4-digit PIN for the worked solution. Can't escape actual learning.` | `You work the method. A 4-digit parent PIN unlocks the worked solution. Can't escape actual learning.` |
| 15 | `components/HeroPreview.tsx` | 55 | `Parents only` | `Full solution` |
| 16 | `components/HeroPreview.tsx` | 58 | `Answer behind a 4-digit PIN` | `Needs the 4-digit parent PIN` |
| 17 | `components/ParentGate.tsx` | 21 | `Enter the 4-digit grown-up code.` | `Enter the 4-digit parent PIN.` |
| 18 | `components/ParentGate.tsx` | 46 | `Parents only` | `Full solution` |
| 19 | `components/ParentGate.tsx` | 100 | `Demo mode: any 4-digit code works (real PIN check needs sign-in).` | `Demo mode: any 4-digit PIN works. Real PIN checks need sign-in.` |
| 20 | `components/chat/ChatEmptyState.tsx` | 33 | `Hints first. Answer stays parent-locked.` | `Hints first. The full answer needs the PIN.` |

### 8.4 Reviewed and intentionally kept

Do not change these. They address parents directly on parent-facing surfaces, which is correct and not babyish. Listing them so you do not churn them.

| File | Line | Text |
| --- | --- | --- |
| `app/page.tsx` | 32 | `I'm a parent` (CTA to `/for-parents`) |
| `app/login/page.tsx` | 64 | `Parent?` followed by `See how CEAL works` |
| `app/signup/page.tsx` | 80 | `Parent email` (form label) |
| `app/for-parents/page.tsx` | 11 | `For parents & guardians` |
| `app/for-parents/page.tsx` | 41 | `What you unlock with the PIN` |
| `lib/types.ts` | 28 | `// Parent-only fields` (code comment, not rendered) |

### 8.5 Additional copy improvements while you are in these files

| File | Line | Current | Replacement | Why |
| --- | --- | --- | --- | --- |
| `components/HintList.tsx` | 57 to 58 | `Hint {level} of {total}` | unchanged | Correct already |
| `components/chat/ChatEmptyState.tsx` | 30 | `Stuck on percents` | `Stuck on percents` | Correct already |
| `components/chat/Composer.tsx` | 126 | `Ask a question, or switch to Coach for homework hints…` | `Ask a question, or switch to Coach for homework hints` | Trailing ellipsis in a placeholder adds nothing |
| `components/chat/Composer.tsx` | 125 | `Math problem to coach…` | `Paste the math problem` | An imperative placeholder is clearer than a noun phrase |

Also replace every straight apostrophe currently escaped as `&apos;` with a typographic apostrophe `’` where the file already uses curly quotes elsewhere, for consistency. `app/for-parents/page.tsx` lines 32 and 33 already use `’` and `“ ”`, while other files use `&apos;`. Pick `’` and be consistent. This is cosmetic and lowest priority.

---

## 9. Icons

`webapp/components/Icons.tsx` contains 11 icons at `viewBox="0 0 24 24"` with `stroke-width="1.8"`. The stroke weight and grid are consistent and correct. The problem is that they are generic outline shapes that could belong to any product.

The two surfaces where a custom treatment pays off most, because they are the highest-visibility and most product-specific, are **the four empty-state tiles** in `components/chat/ChatEmptyState.tsx` and **the hint and lock states** in `components/HintList.tsx`.

Direction: keep the 1.8 stroke and the 24 grid, and add exactly one filled shape per icon in `--color-primary-100` behind the stroke, so each icon reads as a small illustration of a workbook object rather than a generic pictogram.

| Icon | Change |
| --- | --- |
| `IconWorksheet` | Add a folded top-right corner and fill one of the three ruled lines with `--primary-100` |
| `IconUpload` | Replace the generic up-arrow with a page corner lifting off a stack, arrow implied by the lift |
| `IconHint` | Keep the bulb outline, add three short radiating chalk ticks at 8, 12, and 4 o'clock, and fill the bulb interior with `--primary-100` |
| `IconTwin` | Already fills the back page. Offset the two pages by 2 more units so the pairing reads faster at 18px |
| `IconLock` | For the student-facing locked hint, shape the keyhole as a small question mark rather than a circle and slot. It signals "not yet earned" instead of "forbidden". |
| `IconPin` | Keep as is. It appears on parent surfaces where a literal keypad read is correct. |

This section is optional. Ship it only if sections 1 through 8 are complete.

---

## 10. Execution order

Work in these phases. Each phase should build, typecheck, and be visually verifiable on its own before you start the next. Run `npm run lint` in `webapp/` after each phase.

### Phase 0: Token foundation (prerequisite, small)

Nothing else in this document works without it.

1. Rewrite the `@theme` and `:root` blocks in `webapp/app/globals.css` per sections 1.2 through 1.8, including the compatibility aliases in section 1.9. Because the aliases keep the old variable names alive, **the entire app should still render correctly after this step with no component changes**, just in the new palette. If anything breaks, an alias is missing.
2. Repoint `--color-lock` to `--color-secondary-500` per section 1.9. Verify that the PIN gate, the signup PIN card, the hero preview footer, and the `/for-parents` icon chips all turn plum, and that nothing else does.
3. Change the grade band overrides per section 1.6 so the primary accent no longer changes per user.
4. Swap fonts in `webapp/app/layout.tsx` per section 2.1 and add the size scale tokens from section 2.2.

**Verify:** every page still renders, the palette is warm paper with teal, the PIN surfaces are plum, and no user sees an amber primary button.

### Phase 1: Buttons, header, and account menu (highest visibility, lowest effort)

1. Add `.btn`, `.btn-sm`, `.btn-md`, `.btn-lg`, `.btn-primary`, `.btn-secondary`, `.btn-quiet`, `.btn-solution`, `.link-text`, `.link-text--solution` to `globals.css` per section 3.
2. Migrate every call site in the table in section 3.8.
3. Delete `.btn-accent` and `.btn-ghost` from `globals.css` once nothing references them.
4. Build `components/Avatar.tsx` per section 5.2.
5. Build `components/AccountMenu.tsx` per section 5.3, including the keyboard and outside-click behaviour.
6. Replace lines 327 to 342 of `webapp/app/chat/page.tsx` with `<AccountMenu />`.
7. Extract the shared `components/SiteHeader.tsx` per section 5.5 and make both the marketing header and the chat header use it.
8. Make the header action context-aware per section 3.9, and remove the default right slot so `/login` stops showing a "Sign in" button in its own header.

**Verify:** every button in the app has a visible hover state, a visible pressed state, and a visible focus ring when tabbed to. The chat header shows a contained avatar pill, not loose text. No page shows a plain white rectangle with a grey hairline.

### Phase 2: Math rendering

1. Rewrite `toLatexFragments` in `webapp/components/MathText.tsx` per section 6.4. Rules 1, 2, and 3 are non-negotiable.
2. Add the dollar-sign guard.
3. Fix the `renderMath` catch block so it can never return LaTeX source.
4. Add `MathText` to the four uncovered surfaces in section 6.5.
5. Run every acceptance test in section 6.6 manually by pasting each string into the chat composer.

**Verify:** no backslash is visible anywhere in the UI under any input. No backend change is needed, and you should not make one.

### Phase 3: Copy and voice pass

1. Apply every row of section 8.1 (em dashes in UI text).
2. Apply every row of section 8.3 (grown-up and Parents only phrasing).
3. Apply section 8.2 (em dashes in comments).
4. Leave section 8.4 alone.
5. Apply section 8.5 if time allows.

**Verify:** searching the `webapp/` directory for the character `\u2014` returns zero results in `.ts`, `.tsx`, and `.css` files. Searching case-insensitively for `grown` and for `parents only` returns zero results in rendered strings.

### Phase 4: Colour and type application

1. Replace hardcoded greys throughout components with the new tokens: `#f7f9f8` becomes `--color-surface-sunken`, `#eef2f0` and `#e4ebe8` in `.ceal-hint-locked` become `--color-paper-deep` and `--color-line-strong`, and the hardcoded `#1a2228` values inside `components/Mascot.tsx` become `--color-primary-900`.
2. Apply the type scale from section 2.2 to headings and body copy across all five pages.
3. Apply IBM Plex Mono to PIN inputs (`app/signup/page.tsx` lines 137 and 153, `components/ParentGate.tsx` line 69), the twin answer input (`components/TwinWidget.tsx` line 65), the revealed answer (`components/ParentGate.tsx` line 111), and the progress counters (`components/HintList.tsx` line 17, `components/SessionCard.tsx` line 72). Reduce the letter-spacing hacks on the PIN inputs from `0.4em` and `0.35em` to `0.25em`.

### Phase 5: Card system

1. Add `.card-editorial` and `.card-instrument` and their modifiers to `globals.css` per section 4.
2. Convert the marketing surfaces listed in section 4.1.
3. Convert the product surfaces listed in section 4.2.
4. Apply the sub-surface treatments in section 4.3.

**Verify:** the landing page's four "How it works" items and the `/for-parents` explainer no longer look like the live coaching card. The coaching card, the hero preview, and the empty-state tiles all carry the coloured top spine.

### Phase 6: Mascot

1. Apply items 1, 2, 3, and 6 from section 7.2 to `components/Mascot.tsx`. Those four are the minimum that resolves the placeholder read.
2. Add the `stuck` and `locked` poses from section 7.3 and wire them up: `stuck` in `components/TwinWidget.tsx` when feedback is wrong, `locked` in `components/ParentGate.tsx` while the gate is closed.
3. Apply items 4 and 5 from section 7.2 if budget remains.
4. Add the motion from section 7.4 if budget remains.

### Phase 7: Icons (optional)

Apply section 9 only if everything above is complete.

---

## 11. Definition of done

- [ ] `npm run build` and `npm run lint` both pass in `webapp/`.
- [ ] No visible backslash or LaTeX command appears anywhere in the UI for any of the section 6.6 test strings.
- [ ] Searching `webapp/**/*.{ts,tsx,css}` for `\u2014` returns zero results.
- [ ] Searching `webapp/**/*.{ts,tsx}` case-insensitively for `grown` returns zero results.
- [ ] Searching `webapp/**/*.{ts,tsx}` for `Parents only` and `parent-locked` returns zero results.
- [ ] Every interactive element has a visible `:hover`, `:active`, and `:focus-visible` state.
- [ ] Tabbing through each page reaches every interactive element in a sensible order with a visible focus ring.
- [ ] The chat header shows a contained account control, not loose text.
- [ ] The `/login` page does not show a "Sign in" button in its own header.
- [ ] Marketing cards and product cards are visually distinguishable at a glance.
- [ ] `.btn-accent` and `.btn-ghost` no longer exist in `globals.css`.
- [ ] No backend service, API contract, or database schema was modified. The only files touched under `webapp/app/api/` are two string literals in `chat/route.ts` and one comment plus one log message in `coach/route.ts`.
