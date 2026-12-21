# Direction Mode: Tracks and References

Pick a track, load its file and the shared foundations, then return to SKILL.md for the decision set to output.

## Pick a track

| Surface | Track | Optimises for |
|---------|-------|---------------|
| Dashboards, admin panels, data tables, settings pages, internal and dev tools | [direction/product-ui.md](./direction/product-ui.md) | Information density, calm chrome, scanability, utility copy |
| Landing pages, brand sites, promotional pages, portfolios, pricing pages | [direction/marketing-ui.md](./direction/marketing-ui.md) | Visual impact, storytelling, one-CTA conversion flow |

Tie-breakers: a marketing site *for* a SaaS product is the marketing track; the app behind the login is product. Design them separately. Convert a stranger = marketing; let an operator work = product.

## Shared foundations (load with either track)

- [direction/aesthetic-direction.md](./direction/aesthetic-direction.md): AI-slop signals, restraint philosophy, reference products, polish details. Direction mode reads it after the track pick; Build and the Deslop scope load it first, with no track pick.
- [direction/design-in-code.md](./direction/design-in-code.md): low-fi ASCII wireframing and the copy-what-works workflow. Read before building a new surface from scratch.

## Marketing references (conversion pages only)

Load when the marketing track has a conversion goal. Skip for pure brand/portfolio work and all product UI.

| File | Read when |
|------|-----------|
| [direction/cro.md](./direction/cro.md) | Persuasion tactics, social proof, page length, or a CRO plan |
| [direction/testing.md](./direction/testing.md) | Optimising a page or planning experiments: what to test first, significance rules, scroll-map reading |
| [direction/modern.md](./direction/modern.md) | Personalisation and mobile-first conversion |

For "create a brand kit" or a brand direction board, load [direction/brand-kit-prompt.md](./direction/brand-kit-prompt.md); its Rendering section covers the `imagegen` handoff and the text-only fallback.
