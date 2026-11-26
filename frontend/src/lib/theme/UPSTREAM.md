# Astryx Neutral token snapshot

Theme 2 (“Astryx”) in MATA SIDIK adapts token values from Astryx Neutral. It does **not** bundle the Astryx React component runtime.

## Source

| Item | Value |
| --- | --- |
| Package | `@astryxdesign/theme-neutral` |
| Version | `0.7.17` |
| Files read | `dist/theme.css`, `src/neutralTheme.ts`, `fonts.css`, `README.md` |
| Upstream repository | <https://github.com/meta/astryx> |
| Documentation | <https://astryx.atmeta.com/docs/theme>, <https://astryx.atmeta.com/docs/tokens> |
| Snapshot date | 2026-11-26 |
| License | MIT (Astryx). Figtree font is OFL-1.1. |

## What was copied

- Semantic color values for light and dark.
- Hue surfaces used by badges and tinted cards.
- Radius, control height, border, focus, shadow, type scale, motion, and data-visualization tokens.
- The visual rules used by the existing Svelte components (surface hierarchy, flat cards, subtle borders, pill badges, soft chart palette).

## What was changed

1. Astryx expresses light/dark as `light-dark()` tuples. This app pre-resolves them into `[data-theme='astryx'][data-mode='light']` and `[data-mode='dark']` blocks for wider browser support and deterministic visual tests.
2. Astryx shadows use `oklch(0 0 0 / a)` and `oklch(1 0 0 / a)`. They are expressed as equivalent `rgb(0 0 0 / a)` and `rgb(255 255 255 / a)` values.
3. Astryx token names are mapped to app aliases (`--app-*`) so components keep the app’s semantic roles and do not depend on vendor internals.
4. Astryx component-level theme overrides are not copied because this app uses Svelte components, not Astryx React components.
5. Theme 1 values live in the same file and preserve the existing neobrutalist appearance.
6. Astryx action roles are mapped to semantic colors instead of the upstream neutral accent: primary uses Astryx info blue (`#0074e2` light / `#6d9cfe` dark), secondary uses Astryx warning yellow (`#fae19e` / `#453a1c`), and success/warning/danger keep their Astryx status colors. Neutral surfaces stay neutral so data remains easy to read.

## Updating

This is a reviewed snapshot, not an automatic dependency. When updating:

1. Download the new theme package version.
2. Diff the token values in `dist/theme.css` against this file.
3. Update the snapshot and this document.
4. Re-run the theme QA matrix in `docs/plan-astryx.md` §9.
