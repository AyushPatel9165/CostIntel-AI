# CostIntel AI — Design System

**Design direction:** Professional financial analytics for an enterprise SaaS product  
**Current implementation:** Light theme tokens in `frontend/src/app/globals.css`; Tailwind extensions in `frontend/tailwind.config.ts`.

## 1. Product character

The interface should feel calm, precise, trustworthy, and information-dense without becoming crowded. Prioritize readable numbers, clear hierarchy, consistent spacing, and visible provenance over decoration.

Avoid generic AI gradients, excessive glass effects, large decorative cards, unnecessary animations, emoji navigation, and fabricated charts or metrics.

## 2. Color tokens

The current CSS uses HSL custom properties consumed by Tailwind. Preserve these tokens as the source of truth rather than scattering new hex colors through components.

| Token | Current value | Usage |
| --- | --- | --- |
| `background` | `210 20% 98%` | Main page canvas. |
| `foreground` | `222 47% 11%` | Primary text and headings. |
| `card` | `0 0% 100%` | Cards and elevated content surfaces. |
| `primary` | `222 47% 16%` | Primary actions, selected states, and key emphasis. |
| `secondary` | `214 32% 91%` | Secondary controls and low-emphasis surfaces. |
| `muted` | `210 40% 96%` | Quiet backgrounds and placeholders. |
| `muted-foreground` | `215 16% 47%` | Supporting text; keep readable at small sizes. |
| `accent` | `215 25% 93%` | Subtle highlights and hover backgrounds. |
| `destructive` | `0 84% 60%` | Destructive actions and critical errors only. |
| `border` / `input` | `214 32% 91%` | Dividers, control outlines, and data table boundaries. |
| `ring` | `222 47% 25%` | Keyboard focus indicator. |

For charts, use a small, consistent palette with adequate contrast. Never encode status by color alone; pair it with text, icons, or patterns. Green/amber/red semantics may be used for positive/caution/critical evidence, but do not imply certainty or accuse a vendor.

## 3. Themes

- **Light:** Current supported visual theme; use the tokens above.
- **Dark:** Tailwind class-based dark mode is enabled, but a complete dark token set is not currently defined. Do not claim dark mode support until all surfaces, charts, focus states, and contrast have been designed and tested.
- Keep colors semantic so a future dark theme can change token values without rewriting components.

## 4. Typography

The application currently uses Tailwind's `font-sans` system stack and antialiased body text; no bundled brand font is configured. Keep the system sans-serif stack unless a deliberate, licensed font decision is approved.

Recommended hierarchy:

| Role | Guidance |
| --- | --- |
| Page title | 28–32 px, semibold; one clear title per page. |
| Section heading | 20–24 px, semibold. |
| Card/table heading | 14–16 px, medium or semibold. |
| Body and form labels | 14–16 px, regular; use consistent line height. |
| Supporting metadata | 12–14 px, muted but still readable. |
| Cost figures | Tabular numerals, consistent currency and precision; distinguish totals from estimates. |
| IDs, technical values | Monospace only where fixed-width comparison improves scanning. |

Use sentence case, concise labels, and explicit units. Never shrink important caveats or confidence labels to decorative microcopy.

## 5. Layout and components

- Use a consistent spacing scale and align page content, controls, tables, and charts to a common grid.
- Prefer restrained corner rounding; the current base radius is `0.5rem`.
- Use clear table headings, row separation, and responsive overflow for dense data.
- Make primary, secondary, destructive, and disabled actions visually distinct.
- Use Lucide icons consistently and pair unfamiliar icons with text labels.
- Keep focus indicators visible and ensure keyboard navigation.
- Provide skeleton/loading, empty, error, and success states using real application state.
- On narrow screens, prioritize the main task and move secondary detail into collapsible sections rather than simply scaling down a desktop layout.

## 6. Data visualization

- Use Recharts consistently with descriptive titles, units, legends, and accessible summaries.
- Show the source period, region, currency, and caveats near relevant charts.
- Do not render placeholder or fake business metrics as if they were live data.
- Distinguish forecast, estimate, actual, demo, and unverified values in text as well as color.
- Keep chart scales honest; do not truncate axes in a way that exaggerates differences.

## 7. Motion and interaction

Use subtle, purposeful transitions for state changes only. Respect reduced-motion preferences. Avoid blocking navigation or hiding important information behind animation.
