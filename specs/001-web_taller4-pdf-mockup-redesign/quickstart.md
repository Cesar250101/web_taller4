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

## US4 continuation - 2026-12-16

- Resumed after the completed US3 checkpoint. T062-T067 implement the
  session-scoped cart drawer, native quantity updates/removal, accessory
  suggestions, discount prices and the four-second confirmation notice.
- Local database `taller4`, `odoo.conf`, HTTP port 8072, version 16.0.2.0.6.
  No production or remote instance was accessed.
- HTTP RED evidence: `tmp/t4_us4_red.log` first exposed an invalid accessory
  fixture (template instead of variant) and a 12-second asset-generation
  timeout. After correcting those, `tmp/t4_us4_red_corrected.log` recorded
  three errors because the missing route returned HTML rather than JSON.
  GREEN: `tmp/t4_us4_green.log`, 3 tests, 0 failed, 0 errors. Coverage includes
  empty state, discounted session cart, native quantity change/removal,
  accessories and JSON 404 on the Other website.
- JavaScript: `node addons/web_taller4/tests/js/test_shop_cart.cjs`
  (10 behavioral checks), `test_cart_notice.cjs` (native delegation,
  success/failure) and `test_cart_drawer.cjs` (timer replacement, four-second
  lifetime, thumbnails, content refresh, removal and network-error recovery)
  pass. The notice adapter was first run before its implementation (missing
  module error); the product optional-configurator regression failed before
  extending the existing adapter. Drawer lifecycle checks were added after
  implementation and have no observed RED cycle.
- XML parses and standalone cart SCSS compiles. Visual changes have no
  meaningful automated RED, as already allowed by the plan.
- The source PDF is available under the module's `Assets/` directory. Its
  actual pages 14 and 15 show the notice and cart drawer (the spec's page
  references are offset). Rendered both pages with Poppler and inspected
  them; aligned the notice to the lower-left and kept drawer totals/actions
  outside the scrollable product list. This is source-reference inspection,
  not a side-by-side browser fidelity sign-off.
- Browser checkpoint T068 remains blocked: `cua.getState()` returned no
  browsers, and creating an in-app browser returned
  `Browser is not available: iab`. Checks 9/10, 1440/375 px usability and
  actual confirmation latency SC-004 have NOT been verified. A mocked
  four-second timer does not measure RPC-to-visible-notice latency.
- The first full suite (`tmp/t4_us4_full.log`) exposed an existing isolation
  fixture conflict when Taller4 already owns the local test host. Updated
  `test_http_isolation.py` to release and flush that host before assigning
  it to Other. Full run: 103 tests, 2 failed and 6 errors, all in the two
  isolation methods' subtests after that domain collision aborted their
  transactions. Final corrected run after upgrading the latest templates:
  `tmp/t4_us4_final_verify.log`, 6 tests, 0 failed, 0 errors
  (`TestHttpIsolation` and `TestHttpCartDrawer`). The full suite was not
  repeated after the fixture correction. Existing `queue.job.lock` registry
  diagnostics and a missing filestore attachment also appear in the logs;
  neither was modified by this change.
- Final JavaScript checks all pass, including Node syntax checks of the four
  modified JS files after processing them with Odoo's own transpiler.
  `git diff --check`, Python AST parsing, XML parsing and cart SCSS compilation
  also pass. The existing untracked `Assets/` files were read as references
  and were not modified or added to Git.
- Resume at T068 after a browser becomes available. US5 and later phases
  remain unstarted; the skill requires stopping on a failed non-parallel
  checkpoint. No extension hooks are registered (`.specify/extensions.yml`
  is absent).

## US4 browser checkpoint closed (2026-12-16, Playwright + Edge)

Computer Use had no browser, so the checkpoint is verified with the Playwright
package already installed in `.venv` driving the installed Edge headless:

- **SC-004 measured**: from the click on "AGREGAR AL CARRO" to the notice being
  visible: **360 ms** (`tmp/shots/cart-notice.png`). Notice text reads
  "¡Listo! Tu producto ha sido agregado al carro / VER CARRO", the header count
  goes from empty to 1 and stays visible.
- **Cart drawer**: "VER CARRO" opens `#t4_cart_drawer` with "TU CARRO (1)",
  "Retiro gratis en tienda · Luis Pasteur 6677", one line (brand, product,
  "M, ROJO", $ 61.990, stepper, Eliminar), Subtotal / Descuentos / Despacho /
  Total estimado. No console errors (`tmp/shots/cart-drawer.png`).
- **Hero (FR-010)**: next moves slide 0 -> 1, dot 3 -> slide 2, three dots
  visible. Mega-menu opens with 4 category columns; the side menu offcanvas
  opens.
- **Responsive**: 1440 px and 390 px on /taller4, /contacto, /se-parte,
  /marcas, /coleccion/nuevo, /shop and /cambios-y-devoluciones: no horizontal
  overflow; the only wider-than-viewport nodes are the marquee tracks inside
  their `overflow:hidden` rails.
- **Images**: after scrolling the lazy images, `document.images` reports zero
  broken files for the design imagery (all `static/src/img/reference/*.webp`).
  Product photographs and brand logos do answer 500: the local filestore is
  empty (see research R14); that is database state, not markup.
- **Module suite after the HTML swap**: `--test-tags /web_taller4`, 109 tests,
  0 failed, 0 errors (`tmp/t4_full_ref5.log`); the three Node scripts
  (`test_shop_cart`, `test_cart_notice`, `test_cart_drawer`) pass.

## Brand logos (2026-12-16, version 16.0.2.0.8)

- Brand tiles (Home rail and `/marcas`) now show the artwork of
  `Assets/Taller4Fotos/Marcas`; the file/name table and the misfiled-folder
  finding are in research R15. 14 of the 98 active brands of `taller4` resolve
  to a logo, the rest keep the brand name.
- Tests added in `tests/test_reference_design.py`: shipped artwork by name
  (case/accent insensitive), uploaded `marca_imagen` still wins, no artwork and
  other websites give no logo, every shipped file exists, the search
  autocomplete falls back to the artwork, and `/marcas` renders the static logo
  for a brand named like one.
- Browser (Playwright + Edge, `:8072`): `/marcas` 98 tiles with 14 logos, 84
  name tiles, 0 broken images; the Home rail shows the logos of Yo te Cielo,
  Zibbā, Zoco di Mani and Amelia Gómez on their own brands; typing "zoco" in
  the header search suggests `ZOCODIMANI` with the `zoco-di-mani.webp`
  thumbnail; no console errors (`tmp/shots/marcas-grid.png`,
  `home-brands-rail.png`, `search-brand-logo.png`).
- Suite: `--test-tags /web_taller4`, 115 tests, 0 failed, 0 errors
  (`tmp/t4_full_brands.log`), plus `TestReferenceDesign` 10/10 and
  `TestSearchText` 7/7 after the autocomplete fallback.
- **HTTP tests need `--http-port=8072`.** `HttpCase` does not start its own
  server: it talks to `http://127.0.0.1:<odoo.conf http_port>`. The development
  database has a long-running Odoo on 8069 (VS Code debug session), so a run
  without the flag is answered by that process — stale code, 90 s timeouts and
  the misleading `AttributeError: 'website' object has no attribute
  '_t4_brand_logo'` seen on 2026-12-16. Free port 8072 first (stop any dev
  server) and always pass the flag.
