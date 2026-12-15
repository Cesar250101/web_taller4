# Quickstart: validate the Taller4 redesign

## Prerequisites

- A **local, isolated test database** that has `method_minori` and `web_taller4` installed and a website named `Taller4` (never a production database; Constitution IV).
  - **Chosen**: database `taller4` on localhost:5432, run with `odoo.conf -d taller4`.
  - State observed on 2026-12-15:

    | Item | Observed |
    |---|---|
    | Modules | `web_taller4` 16.0.1.0.0, `method_minori` 16.0.1.3.0, `website_sale_loyalty`, `website_sale_stock`, `base_vat` and `auth_signup` installed; `website_sale_wishlist`, `website_sale_delivery` and `l10n_cl` not installed |
    | Websites | "My Website" (1), "Taller4" (2), "PJMS" (3) |
    | Data | 98 active brands; only 2 published products |
    | Website-editor copies | 1 website-specific copy of a `web_taller4.*` view, which serves as the case for T041a |

  - The catalog below must be loaded before the manual checks; automated tests create their own data (T003).
- Catalog data: products with `marca_id`, 2-level public categories (Mujer, Hombre, Deco, Accesorios, Beauty, Regalos, with subcategories), the variant attributes Color (display type color), Talla and Material, and at least 13 products in one category.
- The Taller4 website pricelist is set to show the discount (discount policy "show public price & discount"). One pricelist rule must give at least 2 products a discount.
- Delivery carriers "Retiro en tienda" (price 0) and "Despacho a domicilio" are published for the Taller4 website. At least one payment provider is enabled in test mode.
- Website settings:
  - "Comunidad T.4 URL" points to the ConceptStore portal login.
  - "Correo de contacto" is a test mailbox.
- A second website exists on the same database to check isolation.
- Remember the debugger process behaviour described in project memory when running `-u` locally.

## Upgrade and tests

```bash
# from c:\Program Files\Odoo 16\server
python odoo-bin -c <local-test.conf> -d <taller4_test_db> -u web_taller4 --stop-after-init
python odoo-bin -c <local-test.conf> -d <taller4_test_db> -u web_taller4 --test-tags /web_taller4 --stop-after-init
```

Expected: the upgrade runs without errors, the migration to `16.0.2.0.0` logs the settings it applied and the website-specific page copies it backed up, and every `web_taller4` test passes.

## Scenario checks

| # | Check | Expected | Spec |
|---|---|---|---|
| 1 | Open `/taller4` at desktop width and compare it with PDF pages 3–7 | Sections appear in order; no "despacho gratis" text; the hero autoplays across 3 slides; the ribbon and brand strip scroll and pause on hover | US1, FR-009–014 |
| 2 | Reload Home 10 times | At least 5 different brands appear first | SC-005 |
| 3 | Click Menú, then CATEGORÍAS | The side panel matches PDF p.8; the mega-menu matches p.9; "Cerrar" works | FR-004/005 |
| 4 | Open the site in a fresh private window | The cookie bar shows Aceptar / Configurar and does not return after answering | FR-007 |
| 5 | Open `/shop/category/mujer`, apply size + color + brand + price, sort "Más vendido", go to page 2 | 12 products per page, numbered pager, filters kept; "Limpiar filtros" resets them | US2, FR-015–017 |
| 6 | Search "chaketa", "anteojo", "ceramica", "CARDIGAN", "sandalia", "polerón", "aros", "vela", "bikini", "pijama" | At least 9 of 10 bring the intended products on page 1; suggestions appear while typing | SC-003 |
| 7 | Look at a discounted product in the grid, on its product page and in the cart | "-XX%" badge, red price, regular price struck through; it appears in OFERTAS | FR-019 |
| 8 | Product page of a product in Mujer › Sweaters y polerones | The breadcrumb levels link correctly; the accordions toggle; the heart adds it to favorites, visible from Mi cuenta | US3, FR-021/022/022a |
| 9 | Quick-add from a card | The "¡Listo!" notice appears within 1 s and closes after about 4 s; the header count updates | FR-023, SC-004 |
| 10 | Open the drawer and change a quantity, then remove a line | Totals and count update without a page reload; "Completa tu look" is shown | FR-024 |
| 11 | Check out as a guest without accepting the terms | Payment is blocked with a message | US5-1 |
| 12 | Check out as a guest with an invalid RUT, then a valid one, store pickup, test provider | The RUT error is shown; the order is paid on one page; the partner has the consent dates | US5, FR-025a |
| 13 | Register at `/contacto` (Círculo) without and with the marketing opt-in; export the "Círculo Taller 4" list | Both consents appear in the export; none are blank | US6, SC-007 |
| 14 | Submit the Sé parte form and the Escríbenos form | An email with all fields is queued to the test mailbox; the contact form has no terms checkbox | US7, FR-026/030/031 |
| 15 | Click every footer link | Each legal and help page opens and can be edited in the editor | FR-033 |
| 16 | Phone width (375 px) on Home, a listing, a product, the cart and checkout | Usable layouts; Home matches PDF p.25 | FR-008 |
| 17 | Open the second website's home, `/shop`, a product, the cart and checkout | No `t4-` markup; native look and multi-step checkout unchanged | FR-034, SC-006 |
| 18 | Search every public page for `XX.XXX`, `[Marca]` and `[Razón social]` | No matches | SC-008 |

## Visual fidelity

Take screenshots of each PDF view at 1440 px and 375 px and review them side by side with the PDF pages listed in the spec. The reviewer signs off view by view (SC-001).

## US2 continuation — 2026-12-15

- Resumed the existing uncommitted listing/search implementation (T042–T054).
  No prior RED evidence accompanied these files; the continuation must not claim
  that their original test-first cycle was observed.
- Added the missing `static/src/scss/shop/t4_products.scss` asset, including the
  three-column desktop grid, two-column phone grid, collapsible filters,
  numbered pager, sale prices, and native autocomplete styling.
- Reviewed the source PDF pages 10–11. The automated browser entry point returned
  `No browser is available`; the 1440/375 px visual and interactive review of the
  listing remains pending. SCSS compilation and HTTP assertions do not establish
  visual fidelity or verify the client-side filter/quick-add interactions.
- Local upgrade to `16.0.2.0.2` ran the listing migration: website 2 page size
  changed from 20 to 12; `search_text_filled = 0`. Other website settings were
  left unchanged by that migration.
- The first full run executed 81 tests: 2 failures and 1 error. The sales-ordering
  checks exposed SQL NULL quantities preceding numbers in descending order.
  Added `default=0` and a `16.0.2.0.3` migration that initialized 22,938 legacy
  quantities on the local database. The quick-add fixture also needed a name
  that places its product on the first page. HTTP helpers now flush pending
  fixture writes before making requests.
- SC-003: all 10/10 queries passed against the controlled test catalog. This
  measures search behavior with known products, not coverage of the live catalog.
- Variant cards currently link to the product page to choose options. The
  in-listing native variant configurator requested in research R4 remains open;
  single-variant quick-add is implemented, with the US4 notice still pending.
- Focused run on `16.0.2.0.3`: 26 tests, 0 failures, 0 errors
  (`TestHttpShop`, `TestShopUpgrade`, `TestSalesQty`), including a new combined
  brand/size/color/material/price filter test and legacy NULL migration test.
  Logs: workspace `tmp/t4_us2_tests.log` (full initial run) and
  `tmp/t4_us2_verify.log` (focused corrected run). A full suite was not repeated
  after the correction. The pre-existing `queue.job.lock has no table` registry
  error also appears, independently of the test result.
- Added a separate rotation regression: selecting a brand incorrectly moved it
  to the front. Observed RED 1/1, removed that promotion, then GREEN 4/4
  `TestShopUpgrade` tests (migration checks plus brand order). Logs:
  `tmp/t4_us2_rotation_red.log`, `tmp/t4_us2_rotation_green.log`.
- Continuation point: finish T051 (variant configurator), then complete T055 in a browser
  before closing US2. US3 and subsequent phases remain unstarted.
