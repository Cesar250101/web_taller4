# Product badges (mockup PDF, December 2026)

## Objective
Show the offer, discount percentage and out-of-stock states on product cards as the mockup does.

## Scope
Listing, home "Lo nuevo", product page, related products and favorites. Cart drawer unchanged.

## Decisions
- Mockup pp. 2, 3, 11, 12: white badges, top left; "NUEVO" graphite text, "-XX%" red text; red bold sale price with struck regular price.
- The mockup has no out-of-stock state. "AGOTADO" reuses the same white badge and replaces the other badges.
- Sold out = ribbon type agotado/fuera_stock, or a tracked product that disallows out-of-stock orders and has no free quantity in the website warehouse. No new module dependency.

## Tasks
- [x] T1 Sold-out rule and shared badge template, with tests
- [x] T2 Apply badges to the five product surfaces
- [x] T3 Mockup styling in one stylesheet

## Route
Inline: the context was already loaded while exploring.

## Evidence
- RED: `--test-tags t4_badges`: 1 failed, 3 errors of 5.
- GREEN: TestBadges, TestHttpProduct, TestHttpShop: 0 failed, 0 errors of 43.
- Full suite (before the portal change): 0 failed, 1 error of 159 (contact form HTTP read timeout).
- Pending: visual check in a browser; no commit (the worktree holds earlier uncommitted changes in shared files).

## Follow-up
- Mi cuenta: the ConceptStore link moved to the side column below "Cerrar sesión" and is also shown to administrators.
