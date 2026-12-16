---
description: "Task list for the Taller4 website redesign to the developer mockup (PDF)"
---

# Tasks: Taller4 website redesign to the developer mockup (PDF)

**Input**: Design documents from `addons/web_taller4/specs/001-web_taller4-pdf-mockup-redesign/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/routes.md, quickstart.md

**Tests**: Included. Constitution Principle V requires test-first work wherever a deterministic runnable test exists (see research.md R13). Visual fidelity has no meaningful automated RED and is checked by the side-by-side PDF review in quickstart.md.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to (US1–US9)
- All paths are relative to `addons/web_taller4/`

## Conventions for every task

- **Guard**: every template, controller or JS change that affects global templates (`website.layout`, `website_sale.*`, `portal.*`, `auth_signup.*`) renders new markup only when `website._t4_is_taller4()` is true, and calls `super()` or renders the original markup otherwise (research.md R1).
- **Styles and copy**: all styles are scoped under `.t4-body`; UI copy is in Spanish (es_CL); code, comments and identifiers are in English.
- **Manifest**: every new data, view, asset or test file is registered in `__manifest__.py` in dependency order.
- **Running tests**: `python odoo-bin -c <local-test.conf> -d <taller4_test_db> -u web_taller4 --test-tags /web_taller4 --stop-after-init` on the isolated test database (quickstart.md), never production.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, version and skeleton files.

- [x] T001 (done 2026-12-15: database `taller4`, local, `odoo.conf` + `-d taller4`; results recorded in quickstart.md and research.md R2) Confirm with the user which local test database has `method_minori` and the `Taller4` website, and record the database name and conf file in `specs/001-web_taller4-pdf-mockup-redesign/quickstart.md`. Also record which of `website_sale_wishlist`, `website_sale_loyalty`, `website_sale_delivery`, `website_sale_stock` and `base_vat` are already installed there, and which other websites that database hosts (research.md R2, "Impact on the other websites"). This blocks every test run.
- [x] T002 Update `__manifest__.py`:
  - set version `16.0.2.0.0`;
  - add `method_minori`, `website_sale_wishlist`, `website_sale_delivery`, `website_sale_loyalty` and `base_vat` to `depends` (research.md R2);
  - keep the existing data order.
- [x] T003 [P] Create the tests package `tests/__init__.py` and a shared fixture `tests/common.py`:
  - creates the Taller4 website (or reuses the existing one) and a second website named "Other";
  - creates 2-level public categories Mujer > Sweaters y polerones;
  - creates 2 brands with logos and 15 published products with brand, category and the attributes Color, Talla and Material;
  - creates a pricelist with `discount_policy = 'without_discount'` and one discount rule.
- [x] T004 [P] Create the migration skeleton `migrations/16.0.2.0.0/post-migrate.py`. It contains a `migrate(cr, version)` that locates the Taller4 website and logs each step; the steps are filled in by later tasks.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Guard, settings, consent fields, tokens and isolation test that every story relies on.

**⚠️ CRITICAL**: no user story work starts until this phase is complete.

- [x] T005 [P] Write the failing test `tests/test_website_settings.py`:
  - `_t4_is_taller4()` is true only for Taller4;
  - `website.t4_contact_email` defaults to `contacto@taller4.cl`;
  - `website.t4_community_url` defaults to empty.
  - Cites data-model.md `website.t4_community_url` and `website.t4_contact_email`.
- [x] T006 [P] Write the failing test `tests/test_http_isolation.py` (HttpCase): on the "Other" website, `/`, `/shop`, a product page and `/shop/cart` contain no `t4-` class and no `s_t4_` markup (SC-006). They also contain no wishlist button (`o_add_wishlist`) and no Taller4 delivery carrier, i.e. nothing introduced by the newly installed dependencies. The coupon form and stock messages, which come from modules already installed, stay as they were (research.md R2).
- [x] T007 Create `models/website.py`:
  - add `t4_community_url` and `t4_contact_email` (data-model.md `website.t4_community_url`, `website.t4_contact_email`) and the method `_t4_is_taller4()`;
  - register the file in `models/__init__.py`;
  - make T005 pass.
- [x] T008 [P] Create `models/res_config_settings.py` and `views/res_config_settings_views.xml`, exposing `t4_community_url` and `t4_contact_email` as related fields in the Website settings, inside a "Taller4" block.
- [x] T009 [P] Create `models/res_partner.py` with the consent fields `t4_first_name`, `t4_last_name`, `t4_circulo_member`, `t4_terms_accepted_at`, `t4_marketing_optin` and `t4_marketing_optin_at`, following data-model.md `res.partner.t4_first_name`, `res.partner.t4_last_name`, `res.partner.t4_circulo_member`, `res.partner.t4_terms_accepted_at`, `res.partner.t4_marketing_optin` and `res.partner.t4_marketing_optin_at`.
  - Add the helper `_t4_set_marketing_optin(value)`, which also stamps `t4_marketing_optin_at`.
- [x] T010 [P] Create `models/sale_order.py` with `t4_terms_accepted_at` (data-model.md `sale.order.t4_terms_accepted_at`).
- [x] T011 Fix the existing guards so markup does not leak to other websites:
  - in `views/website_sale_templates.xml`, wrap the existing `t4-shop-wrapper` classes and the brand-on-card block in `website._t4_is_taller4()`;
  - in `views/layout/t4_header.xml`, switch to the helper;
  - make T006 pass.
- [x] T012 [P] (Moon Rock set provisionally to `#6B625C` as `--t4-moon-rock`, pending client confirmation; spec FR-001 not edited) Rewrite `static/src/scss/t4_tokens.scss`:
  - the mockup palette (Moon Rock 17-1210, Warm Gray 2C `#CBC4BC`, rose `#F0DDD7`, graphite `#2A2624`, red `#C62828`) and the Jost and Cormorant Garamond type scale (FR-001), as `--t4-*` custom properties scoped to `.t4-body`;
  - leave `static/src/scss/primary_variables.scss` untouched (research.md R1);
  - Moon Rock has no hex in the spec: sample it from the PDF render (the "Sé parte de Taller 4" band, PDF p.6) with a color picker, use it provisionally, and record it as "pending client confirmation" in spec FR-001 until the client confirms it.
- [x] T013 Replace the Google Fonts link in `views/layout/t4_header.xml` (guarded) with Jost and Cormorant Garamond italic.
- [x] T014 (done 2026-12-15: RED = both test classes errored in setUpClass on the missing `_t4_disable_wishlist_on_other_websites`; GREEN = 8 tests, 0 failed, 0 errors on `taller4`) Run the `web_taller4` tests on the test database and confirm T005 and T006 are green. Record the observed result in the ODD feature document.

**Checkpoint**: the guard is centralized and the isolation test is green, so story work can start.

---

## Phase 3: User Story 1 – Home and global navigation (Priority: P1) 🎯 MVP

**Goal**: the new header, side menu, mega-menu, footer, cookie bar and Home made of editable snippets, as on PDF pages 3–9 and 25.

**Independent Test**: quickstart.md checks 1–4 and 16 (Home only), plus the isolation test still green.

### Tests for User Story 1

- [x] T015 (done 2026-12-15, W2a: RED 11/23 failing, GREEN 24/24 on `taller4`) [P] [US1] Write the failing test `tests/test_brands.py`:
  - `website._t4_brands_rotated()` returns only active brands that have a logo, keeps their relative alphabetical order, and puts a different brand first across seeded random offsets;
  - `_t4_brands_rotated(category)` returns only brands with published products under that top category (research.md R3).
- [x] T016 (W2a: logo route + layout checks; done 2026-12-15, W2b: RED 11/35 failing, GREEN 35/35 on `taller4` for the `/taller4` sections part, `TestHttpHome`) [P] [US1] Write the failing HttpCase test `tests/test_http_pages.py`:
  - `/taller4` returns 200 on Taller4 and contains `s_t4_hero`, `s_t4_ribbon`, `s_t4_new_arrivals`, `s_t4_categories`, `s_t4_shop_look`, `s_t4_brands`, `s_t4_about`, `s_t4_store`, `s_t4_join_banner` and `s_t4_instagram` in that order, with no text "despacho gratis";
  - `/t4/marca/<id>/logo` returns an image for an active brand and 404 for an inactive one.

### Implementation for User Story 1

- [x] T017 (done 2026-12-15, W2a: RED 11/23 failing, GREEN 24/24 on `taller4`) [US1] Add `_t4_brands_rotated(category=None)` to `models/website.py`, following research.md R3: sudo read of `method_minori.marcas`, `read_group` on published products for the category filter, and a random-offset rotation. This makes T015 pass.
- [x] T018 (done 2026-12-15, W2a: RED 11/23 failing, GREEN 24/24 on `taller4`) [P] [US1] Create `controllers/t4_brand.py` with the route `/t4/marca/<int:marca_id>/logo` (contracts/routes.md): sudo, active brands only, returns `marca_imagen` with cache headers.
  - Register it in `controllers/__init__.py`.
- [x] T019 (done 2026-12-15, W2a: RED 11/23 failing, GREEN 24/24 on `taller4`) [US1] Rebuild the header in `views/layout/t4_header.xml`, overriding the header slot of `website.layout` behind the guard (FR-002/003):
  - "Menú" button, larger logo, search bar wired to the native search with autocomplete;
  - Comunidad T.4 icon, hidden when `website.t4_community_url` is empty (FR-029); Mi cuenta icon; Carro icon with a red count;
  - top menu LO NUEVO, CATEGORÍAS, MARCAS, OFERTAS (`/shop?ofertas=1`), SÉ PARTE, with the active entry underlined according to the request path.
- [x] T020 (done 2026-12-15, W2a: RED 11/23 failing, GREEN 24/24 on `taller4`) [P] [US1] Create the side menu `views/layout/t4_side_menu.xml` as a Bootstrap 5 off-canvas from the left (FR-004). Entries: Inicio, Lo nuevo, Categorías (an expandable list of the top public categories), Marcas, Ofertas, Sé parte, Nosotros, Contacto, Comunidad T.4 and Mi cuenta.
- [x] T021 (done 2026-12-15, W2a: RED 11/23 failing, GREEN 24/24 on `taller4`) [P] [US1] Create the mega-menu `views/layout/t4_mega_menu.xml`, rendered from the 2-level `product.public.category` tree (FR-005): one column per top category with its subcategories, a "Ver todo …" link per column, and a bottom row with "Servicios · Quiero estar en Taller 4" (`/se-parte`) and "Cerrar".
- [x] T022 (done 2026-12-15, W2a: mobile search collapse is done in CSS (second grid row); JS covers mega-menu and active entry; assets compile, not browser-tested) [P] [US1] Create `static/src/js/t4_header.js` (publicWidget):
  - open and close the mega-menu (on click, and on Escape);
  - mark the active top-menu entry;
  - on mobile, collapse the search under the logo bar (PDF p.25).
- [x] T023 (done 2026-12-15, W2a: RED 11/23 failing, GREEN 24/24 on `taller4`) [US1] Rebuild the footer in `views/layout/t4_footer.xml`, overriding the footer slot behind the guard (FR-006):
  - logo and tagline;
  - newsletter field plus a privacy checkbox (form posts to `/t4/newsletter`; the endpoint comes in US9);
  - the columns Tienda, Ayuda y legal (the 7 legal and help URLs in contracts/routes.md) and Contacto;
  - Webpay, Mercado Pago and "Sitio seguro" marks;
  - the copyright line, with legal name and RUT taken from `website.company_id` (FR-036 placeholder rule).
- [x] T024 (done 2026-12-15, W2a: RED 11/23 failing, GREEN 24/24 on `taller4`) [P] [US1] Create `views/layout/t4_cookies.xml`, restyling the native website cookie bar for Taller4 with the buttons "Aceptar" and "Configurar" (FR-007).
- [x] T025 (done 2026-12-15, W2a: widget and SCSS ready; first consumer is the ribbon/brands snippets of W2b; assets compile, not browser-tested) [P] [US1] Create `static/src/js/t4_marquee.js` (publicWidget for `.t4-marquee`):
  - continuous scroll by duplicating the track, paused on hover;
  - no animation when `prefers-reduced-motion` is set (spec edge case).
- [x] T026 (done 2026-12-15, W2b: RED 11/35 failing, GREEN 35/35 on `taller4`) [P] [US1] Restyle the 3-slide `views/snippets/s_t4_hero.xml` as on PDF p.3 (FR-010):
  - text block with "VER LO NUEVO" and "VER CATEGORÍAS";
  - image collage, arrows and dots;
  - update `static/src/js/snippets/s_t4_hero/000.js` to hide dots and arrows and skip autoplay when only 1 slide exists.
- [x] T027 (done 2026-12-15, W2b: RED 11/35 failing, GREEN 35/35 on `taller4`) [P] [US1] Create the snippet `views/snippets/s_t4_ribbon.xml`: a black, editor-editable info ribbon using `.t4-marquee` (FR-011). Default messages: compra 100% segura con Webpay y Mercado Pago, nuevas marcas en tienda, retiro en tienda Luis Pasteur 6677.
- [x] T028 (done 2026-12-15, W2b: RED 11/35 failing, GREEN 35/35 on `taller4`) [P] [US1] Create the snippet `views/snippets/s_t4_new_arrivals.xml`, which replaces `s_t4_top_sellers`:
  - the 4 latest published products with a ribbon of `tipo='nuevo'`, a "NUEVO" badge, a quick-add button, the category label and the real price;
  - a "VER TODO LO NUEVO" link to `/coleccion/nuevo` (FR-012);
  - horizontal scroll on mobile.
- [x] T029 (done 2026-12-15, W2b: RED 11/35 failing, GREEN 35/35 on `taller4`) [P] [US1] Restyle `views/snippets/s_t4_categories.xml` as "Explora por categoría": 6 top categories with their images, a "VER TODAS" link, and a 3×2 grid on mobile.
- [x] T030 (done 2026-12-15, W2b: RED 11/35 failing, GREEN 35/35 on `taller4`) [P] [US1] Create the snippet `views/snippets/s_t4_shop_look.xml`, which replaces `s_t4_mid_banner`: an image beside a Warm Gray panel with "SHOP THE LOOK", the title "Combina marcas, *arma tu estilo*" and a "VER LOOKS" button whose link can be edited.
- [x] T031 (done 2026-12-15, W2b: RED 11/35 failing, GREEN 35/35 on `taller4`) [US1] Rebuild `views/snippets/s_t4_brands.xml` as "Nuestras marcas" on a Warm Gray 2C background (FR-013):
  - logos from `website._t4_brands_rotated()` through `/t4/marca/<id>/logo`, inside `.t4-marquee`;
  - a text tile for brands without a logo;
  - a "VER TODAS LAS MARCAS" link to `/marcas`.
- [x] T032 (done 2026-12-15, W2b: RED 11/35 failing, GREEN 35/35 on `taller4`) [P] [US1] Create the snippet `views/snippets/s_t4_about.xml`, which replaces `s_t4_spotlight`: "Más que una tienda colectiva" with an image, two paragraphs and a "CONOCE NUESTRA HISTORIA" link to `/contacto`.
- [x] T033 (done 2026-12-15, W2b: RED 11/35 failing, GREEN 35/35 on `taller4`) [P] [US1] Create the snippet `views/snippets/s_t4_store.xml` ("Nuestra tienda"): store photo, the text "Hay cosas que no caben en una foto", address, opening hours and a "CÓMO LLEGAR" link.
- [x] T034 (done 2026-12-15, W2b: RED 11/35 failing, GREEN 35/35 on `taller4`) [P] [US1] Create the snippet `views/snippets/s_t4_join_banner.xml` ("¿Tienes una marca? Sé parte de Taller 4") with a "QUIERO ESTAR EN TALLER 4" button linking to `/se-parte`.
- [x] T035 (done 2026-12-15, W2b: RED 11/35 failing, GREEN 35/35 on `taller4`) [P] [US1] Restyle `views/snippets/s_t4_instagram.xml` with "SÍGUENOS", "@taller4.cl" and a 6-image strip.
- [x] T036 (done 2026-12-15, W2b: RED 11/35 failing, GREEN 35/35 on `taller4`) [US1] Register the snippets in the "Taller4" panel of `views/snippets/snippets.xml`, using `static/src/img/thumb_*.svg` for the new ones. Remove `s_t4_value`, `s_t4_top_sellers`, `s_t4_newsletter`, `s_t4_mid_banner` and `s_t4_spotlight` (their XML, SCSS and thumbnails) and remove them from `__manifest__.py` (contracts/routes.md, editor contract).
- [x] T037 (done 2026-12-15, W2b: RED 11/35 failing, GREEN 35/35 on `taller4`) [US1] Rebuild `views/pages/home.xml` (`/taller4`) with the sections in the order of FR-009 and no "free shipping" text (FR-014). This makes T016 pass.
- [x] T038 (done 2026-12-15, W2a: RED 11/23 failing, GREEN 24/24 on `taller4`) [P] [US1] Add the SCSS for the header, side menu, mega-menu, footer and cookie bar under `static/src/scss/layout/` (desktop and 375 px), and register it in `__manifest__.py`.
- [x] T039 (done 2026-12-15, W2b: RED 11/35 failing, GREEN 35/35 on `taller4`) [P] [US1] Add one SCSS file per new or restyled snippet under `static/src/scss/snippets/s_t4_*.scss`, matching PDF pp. 3–7 and the mobile layout on p.25, and register them in `__manifest__.py`.
- [x] T040 (done 2026-12-15, W2b: RED 11/35 failing, GREEN 35/35 on `taller4`; version bumped to 16.0.2.0.1, steps in `migrations/16.0.2.0.1/post-migrate.py` calling `website._t4_upgrade_home()`, tested by `tests/test_migration.py`) [US1] Extend `migrations/16.0.2.0.0/post-migrate.py`:
  - set Taller4 `cookies_bar = True`;
  - rebuild the Taller4 top menu: LO NUEVO, CATEGORÍAS, MARCAS, OFERTAS, SÉ PARTE;
  - back up into an `ir.attachment` the HTML of each copy of a module page view that was edited in the website editor for the Taller4 website (keys `web_taller4.*`), then delete those copies (research.md R12).
- [x] T040a [US1] (done in W1 with the new dependency; logic lives in `website._t4_disable_wishlist_on_other_websites()`, which the migration and the test fixture call. It also switches off active website-specific wishlist copies that Odoo creates at install time for websites with an edited header) Extend `migrations/16.0.2.0.0/post-migrate.py`. For every website other than Taller4, create a website-specific copy with `active=False` of each frontend view that the **newly installed** dependencies add. On `taller4` that means only the `website_sale_wishlist` views that inherit `website_sale.*` or `website.*` templates. Never switch off views of already-installed modules such as loyalty and stock (research.md R2, "Impact on the other websites").
  - The step must be idempotent: a second run creates no duplicates.
  - Log every view and website it touches.
  - This makes the dependency part of T006 pass.
- [X] T041 (done 2026-12-15, W2c: browser review at 1440/800/375 px; hero overflow, tablet overlap and image-driven heights fixed in 24de9d1; tests 42/42; open content items: legacy images with baked-in text and only 4 DB categories) [US1] Upgrade the module on the test database, run the tests, and review `/taller4` at 1440 px and 375 px against PDF pp. 3–9 and 25 (quickstart checks 1–4). Record the results.
- [x] T041a [US1] (done 2026-12-15, W2b: before = 1 editor copy `web_taller4.s_t4_hero` (view 2506, website 2), no backups, cookie bar off; after `-u` to 16.0.2.0.1 = attachment `web_taller4_backup_web_taller4.s_t4_hero_w2_v2506.xml` (res website 2, 2498 bytes), 0 `web_taller4.*` copies, `/taller4` sections test green, wishlist copies still inactive on websites 1 and 3 (13 each), cookie bar on, top menu = LO NUEVO/CATEGORÍAS/MARCAS/OFERTAS/SÉ PARTE; second `_t4_upgrade_home()` run returned all zero/False) Verify the migration on the test database. Before upgrading, edit and save `/taller4` in the website editor so that a copy for the Taller4 website exists. After `-u web_taller4`, check that:
  1. an `ir.attachment` holds the backed-up HTML;
  2. `/taller4` shows the new design;
  3. the "Other" website has the dependency views inactive;
  4. running the migration again changes nothing.
  - Record the observed results.
- [x] T041b [US1] (done 2026-12-15, W2c: routes `/t4/snippet/new_arrivals` and `/t4/snippet/brands` + publicWidgets `T4NewArrivals`/`T4Brands` on base `T4SnippetBody`; snippets keep an empty `.t4-snippet-body`; tests `test_snippet_routes.py` RED 12 failing of 42, GREEN 42/42) (added after W2b; reason: once the Home is saved in the website editor, the QWeb inside `s_t4_new_arrivals` and `s_t4_brands` is stored as static HTML, so brands stop rotating and "Lo nuevo" stops updating. This breaks FR-012/FR-013/SC-005.)
  - Make both sections load their content at view time: a small JSON route (e.g. `/t4/snippet/new_arrivals`, `/t4/snippet/brands`, Taller4 only) plus a publicWidget that fills the snippet body on start, in the same way as Odoo's dynamic snippets. The saved HTML then keeps only an empty shell.
  - Add a test that saves the Home arch with static content in those sections and checks that the JSON routes return rotated and current data.

**Checkpoint**: US1 works on its own. Work-unit commit.

---

## Phase 4: User Story 2 – Category listings and search (Priority: P1)

**Goal**: filters, sorting, 12 per page with a numbered pager, sale badges and OFERTAS, quick add, and tolerant search (PDF pp. 10–11).

**Independent Test**: quickstart.md checks 5, 6 and 7 (grid part).

### Tests for User Story 2

- [x] T042 (2026-12-15 continuation: inherited tests, original RED not recorded; 7/7 pass in the full run) [P] [US2] Write the failing test `tests/test_offers.py`:
  - for a pricelist with `without_discount`, a discounted product is "on sale" with a percentage rounded from `list_price` and `price`, and an undiscounted one is not (FR-019);
  - the `ofertas=1` domain returns exactly the discounted products;
  - an expired pricelist item drops the product (spec edge case).
- [x] T043 (2026-12-15 continuation: inherited tests, original RED not recorded; 8/8 pass including SC-003 10/10 queries) [P] [US2] Write the failing test `tests/test_search_text.py`:
  - `product.template.t4_search_text` (data-model.md `product.template.t4_search_text`) is lowercase and accent-free and includes the brand and category names;
  - it recomputes when the name, brand or categories change;
  - the Taller4 search for "chaketa", "ANTEOJO" and "ceramica" finds "Chaqueta", "Anteojos" and "Cerámica".
- [x] T044 (2026-12-15: inherited tests; observed RED in sortable-quantity check, then GREEN 5/5 after zero initialization; POS aggregation is mocked plus a real query smoke check) [P] [US2] Write the failing test `tests/test_sales_qty.py`: the cron method sets `product.template.t4_sales_qty` (data-model.md `product.template.t4_sales_qty`) from confirmed sale and POS lines of the last 90 days and ignores cancelled and older lines.
- [x] T045 (2026-12-15: observed ordering failure and quick-add fixture error; corrected fixtures and NULL sort behavior; final 18/18 HTTP tests pass) [P] [US2] Write the failing HttpCase test `tests/test_http_shop.py`:
  - on Taller4, `/shop` shows 12 products and a pager;
  - `marca_ids=` with 2 brands filters correctly, and `marca_id=` still works;
  - `order=t4_sales_qty desc` and `order=name desc` are accepted;
  - `ofertas=1` lists only discounted products;
  - the "Other" website keeps its native page size.

### Implementation for User Story 2

- [x] T046 (2026-12-15: inherited implementation verified; added default zero and legacy NULL normalization to fix descending sales ordering) [US2] Create `models/product_template.py`:
  - `t4_search_text`, a stored compute with explicit depends (data-model.md `product.template.t4_search_text`), with Python normalization that strips accents (`unicodedata`) and lowercases;
  - `t4_sales_qty`, an indexed integer (data-model.md `product.template.t4_sales_qty`);
  - `_t4_cron_update_sales_qty()`;
  - `_t4_sale_info(website)`, returning `{on_sale, percent, list_price, price}` from `_get_combination_info` for the website pricelist (research.md R5).
  - This makes T042 (helper part), T043 (field part) and T044 pass.
- [x] T047 (2026-12-15: cron registered and configuration test passes) [P] [US2] Create `data/t4_cron.xml`, a daily `ir.cron` that calls `_t4_cron_update_sales_qty`, and register it in `__manifest__.py`.
- [x] T048 (2026-12-15: normalization, recomputation and tolerant search tests pass; SC-003 10/10) [US2] Extend the Taller4 product search in `models/product_template.py` by overriding `_search_get_detail` when the website is Taller4 (research.md R6):
  - add `t4_search_text` to the search and fuzzy fields;
  - normalize the search term the same way before matching.
  - This makes the search part of T043 pass.
- [x] T049 (2026-12-15: public autocomplete and restricted brand payload tests pass; no public brand ACL added) [P] [US2] Create `models/method_minori_marcas.py`, which inherits `method_minori.marcas` with `website.searchable.mixin` so brands appear in autocomplete with their logo URL and the link `/shop?marca_ids=<id>` (data-model.md, method_minori.marcas).
- [x] T050 (2026-12-15: multi-brand/legacy alias, model, offers, sorting, pager and other-website checks pass) [US2] Extend `controllers/main.py` (`WebsiteSaleMarca`), Taller4 only:
  - multi-value `marca_ids` with `marca_id` kept as an alias;
  - `subcateg`;
  - `ofertas=1`, using the pricelist-item pre-filter and then `_t4_sale_info`;
  - the extra sort options `name desc` and `t4_sales_qty desc` in `_get_search_order`;
  - every filter kept in `_shop_get_query_url_kwargs` (contracts/routes.md, shop extensions).
  - This makes T042 (domain part) and T045 pass.
- [x] T051 (2026-12-15, a8df113: cards are native cart forms; variant products open the native configurator in the listing, Cancel closes without adding; HttpCase + Node adapter test green; browser: simple quick-add on :8072 updates the header count with no console errors; the variant modal was not exercised in a browser because the local DB has no published Taller4 product with attributes) [US2] Rebuild the listing templates in `views/shop/t4_products.xml`, inheriting `website_sale.products`, `website_sale.products_item` and the attribute filter templates behind the guard:
  - breadcrumb (Inicio / Categorías / <cat>), top-category tabs and subcategory chips with "Ver todo";
  - "Mostrando a–b de N productos" and the sort selector;
  - a collapsible "Filtrar por" column: Modelo, Talla, Marca (rotated order from `_t4_brands_rotated`), Color as swatches, Precio as the 4 ranges from the PDF mapped to `min_price`/`max_price`, Material; plus "Limpiar filtros";
  - product cards with the "NUEVO" or "-XX%" badge, the red sale price with the struck-through regular price, and the round quick-add button (FR-015–FR-019);
  - an empty state with "Limpiar filtros".
- [x] T052 (2026-12-15: empty state suggests categories; public autocomplete HTTP test passes; native autocomplete styling scoped in T053 SCSS, visual review pending T055) [P] [US2] Restyle the search autocomplete and the "no results" page in `views/shop/t4_products.xml` (scoped), suggesting top categories when nothing matches (spec edge case).
- [x] T053 (done 2026-12-15: missing asset added and registered; standalone SCSS compilation passes, all generated selectors scoped under `.t4-body`; visual/browser verification pending in T055) [P] [US2] Add `static/src/scss/shop/t4_products.scss` for the listing, filters, cards, pager and autocomplete (desktop and mobile), and register it in `__manifest__.py`.
- [x] T054 (2026-12-15: delivered through incremental `16.0.2.0.2` and `16.0.2.0.3` post-migrations because the initial migration already ran; page size 12 on website 2, native autocomplete already enabled; upgrade/idempotence/NULL initialization tests 3/3 pass) [US2] Extend `migrations/16.0.2.0.0/post-migrate.py` to set Taller4 `shop_ppg = 12`, and enable the website's search autocomplete options if needed.
- [x] T055 (2026-12-15: 85/85 tests green; SC-003 10/10; browser on :8072 with seeded test data (14 '[PRUEBA]' products in Mujer, website 2, size x color variants, 2 brands, 20% pricelist rule on 2 of them; pricelist 1 set to without_discount per the quickstart prerequisite): check 5 OK (12 per page, numbered pager, size+color+brand+price+'Más vendido' kept on page 2, Limpiar filtros resets); check 7 OK in grid/OFERTAS (-20% badge, red price, struck regular price) and cart; product page still native until T058; variant quick-add opens the configurator, Cancel adds nothing, confirm adds the chosen variant; 1440/375 px review OK) [US2] Upgrade, run the tests, and run quickstart checks 5, 6 and 7 (grid). Record how many of the 10 SC-003 queries pass.

**Checkpoint**: US1 and US2 work. Work-unit commit.

---

## Phase 5: User Story 3 – Product page (Priority: P1)

**Goal**: the product page as on PDF p.12, with breadcrumbs, variants, accordions, favorites and related products.

**Independent Test**: quickstart.md checks 7 (product part) and 8.

### Tests for User Story 3

- [x] T056 (2026-12-15: 15 tests; RED 1 setUpClass error of 85 before the field existed, then 10 failed + 3 errors of 100 after T057; GREEN 0 failed of 100) [P] [US3] Write the failing HttpCase test `tests/test_http_product.py`:
  - the page of a product in Mujer > Sweaters y polerones contains breadcrumb links to both category levels;
  - a product with no category falls back to Inicio / Tienda;
  - a discounted product shows the badge and the struck-through price;
  - the wishlist add route accepts the product.

### Implementation for User Story 3

- [x] T057 (2026-12-15: Odoo 16 has no eCommerce tab, so the field sits next to the native "eCommerce Shop" group of the Sales tab; form test passes) [US3] Add `t4_materials_care` (data-model.md `product.template.t4_materials_care`) to `models/product_template.py`, and show it on the product form in `views/product_template_views.xml` under the eCommerce tab.
- [x] T058 (2026-12-15: guarded switch replaces the native #wrap on Taller4 only, keeping the native variant widgets; `description_ecommerce` does not exist in Odoo 16, so Descripción shows `description_sale` + `website_description`; the price block is a Taller4 template keeping the native price classes instead of inheriting `website_sale.product_price`; Materiales y cuidados hidden when empty; heart removal via `/t4/wishlist/remove`; product tests green) [US3] Rebuild `views/shop/t4_product.xml`, inheriting `website_sale.product` and `website_sale.product_price` behind the guard (FR-021/022):
  - an automatic breadcrumb from the first public category's parent chain;
  - thumbnail gallery, brand name (hidden when there is none), price with the sale styling, and "Paga con Webpay o Mercado Pago";
  - color swatches showing the selected color name, size buttons and a "Guía de tallas" link to `/guia-de-tallas`;
  - quantity stepper, "AGREGAR AL CARRO" and the wishlist heart;
  - the service notes box;
  - accordions for Descripción (`description_ecommerce`), Materiales y cuidados (`t4_materials_care`) and Cambios y devoluciones (link to `/cambios-y-devoluciones`);
  - "También te puede gustar" from `alternative_product_ids`.
- [x] T059 (2026-12-15: Taller4 favorites page with empty state instead of the native redirect, "Mis favoritos" in the portal home and the side menu; guest and signed-in favorites tests green) [P] [US3] Create `views/shop/t4_wishlist.xml`, which restyles the `website_sale_wishlist` page and makes it reachable from "Mi cuenta" on Taller4 (FR-022a). Guest favorites follow the native session behaviour.
- [x] T060 (2026-12-15: both files compile standalone with libsass, scoped under `.t4-body`; registered with `static/src/js/shop/t4_product.js`) [P] [US3] Add `static/src/scss/shop/t4_product.scss` and `static/src/scss/shop/t4_wishlist.scss`, and register them in `__manifest__.py`.
- [x] T061 (2026-12-15: upgrade to 16.0.2.0.5 and `/web_taller4` tests 0 failed of 100 (parent re-run confirmed); Node cart test 9/9; browser check 8 on :8072 with seeded '[PRUEBA]' products: breadcrumb Inicio / Mujer links to the listing, variant change updates product_id and keeps the -20% badge and red price, Descripción accordion toggles, heart adds and removes per variant and the variant appears in /shop/wishlist (guest), AGREGAR AL CARRO adds without leaving the page; not checked in a browser: 2-level breadcrumb (HttpCase covers it), guest-to-login favorites merge, side-by-side with PDF p.12 (PDF not available); note: the native t-cache="pricelist,product" caches the whole page including the debug asset mode of the first visit) [US3] Upgrade, run the tests, and run quickstart check 8 against PDF p.12.

**Checkpoint**: US3 works. Work-unit commit.

---

## Phase 6: User Story 4 – Add-to-cart notice and cart drawer (Priority: P1)

**Goal**: the "¡Listo!" notice and the right-side cart drawer (PDF pp. 13–14).

**Independent Test**: quickstart.md checks 9 and 10.

### Tests for User Story 4

- [X] T062 (2026-12-16: route-absent run errored on non-JSON responses; corrected fixture/timeout; GREEN 3/3 on local `taller4`, `tmp/t4_us4_green.log`) [P] [US4] Write the failing HttpCase test `tests/test_http_cart_drawer.py`:
  - `/t4/cart/drawer` returns `html` and `cart_quantity` matching the current order;
  - an empty cart returns the empty-state HTML;
  - the route returns 404 on the "Other" website (contracts/routes.md).

### Implementation for User Story 4

- [X] T063 [US4] Create `controllers/t4_cart.py` with the JSON route `/t4/cart/drawer`, which renders `t4_cart_drawer_body` for the current order, including `_cart_accessories()` for "Completa tu look". Register it in `controllers/__init__.py`. This makes T062 pass.
- [X] T064 [US4] Create `views/shop/t4_cart_drawer.xml` with the off-canvas shell (included in the Taller4 layout) and `t4_cart_drawer_body` (FR-024):
  - "TU CARRO (n)" and the "Retiro gratis en tienda" note;
  - each line with image, name, brand, size, a quantity stepper, "Eliminar" and the price with the sale styling;
  - "COMPLETA *TU LOOK*", Subtotal, Descuentos, Despacho ("Se calcula en el siguiente paso") and Total estimado;
  - "SEGUIR COMPRANDO" and "IR A PAGAR", which goes to `/shop/checkout`;
  - the empty state.
- [X] T065 [US4] Create `static/src/js/t4_cart_drawer.js`:
  - open the drawer from the header cart icon and from "Ver carro";
  - change quantities and remove lines through the native `/shop/cart/update_json`;
  - re-fetch `/t4/cart/drawer` and update the header count without reloading.
- [X] T066 (native build has no notification component; guarded cart-handler extension, see research R7; Node adapter and product configurator regressions observed RED then GREEN) [US4] Create `static/src/js/t4_cart_notification.js`, which patches the native website_sale cart notification on Taller4 only (FR-023): text "¡Listo! Tu producto ha sido agregado al carro", product thumbnail, a "VER CARRO" link that opens the drawer, a progress bar, auto-close after about 4 s, and an X button.
- [X] T067 [P] [US4] Add `static/src/scss/shop/t4_cart.scss` for the drawer and the notice, and register the JS and SCSS assets in `__manifest__.py`.
- [X] T068 (2026-12-16: upgraded to 16.0.2.0.7 together with the HTML reference swap; full `/web_taller4` suite 109 tests, 0 failed, 0 errors in `tmp/t4_full_ref5.log`; three Node scripts green. Browser checkpoint closed with Playwright + Edge, since Computer Use had no browser: SC-004 measured at 360 ms, notice text and header count, drawer with the real order line, hero carousel, mega-menu, side menu, no horizontal overflow at 1440/390 px, zero broken design images. See quickstart "US4 browser checkpoint closed".) [US4] Upgrade, run the tests, and run quickstart checks 9 and 10. Record the time until the confirmation appears (SC-004).

**Checkpoint**: all P1 stories (MVP) work. Work-unit commit. Review the slice size before continuing.

---

## Phase 7: User Story 5 – Single-page checkout (Priority: P2)

**Goal**: Tus datos, Entrega, Pago and the order summary on one page (PDF p.15). Payments go through whatever provider is enabled (Q2). This phase is delivered as its own slice and never bundled with other phases.

**Independent Test**: quickstart.md checks 11 and 12, plus the "Other" website keeps the native multi-step flow.

### Tests for User Story 5

- [ ] T069 [P] [US5] Write the failing test `tests/test_checkout_details.py`. Calling the details service with:
  - `accept_terms=False` → refused;
  - an invalid RUT → field error on `vat`;
  - valid data → the order partner gets `res.partner.t4_first_name`, `res.partner.t4_last_name`, `vat`, `mobile` and `res.partner.t4_terms_accepted_at`, and the order gets `sale.order.t4_terms_accepted_at` (data-model.md);
  - `join_circulo=True` → `res.partner.t4_circulo_member` and `res.partner.t4_marketing_optin` are set (data-model.md).
- [ ] T070 [P] [US5] Write the failing HttpCase test `tests/test_http_checkout.py`:
  - on Taller4, `/shop/address` and `/shop/payment` redirect to `/shop/checkout`, which renders `t4_checkout`;
  - `/shop/payment/transaction/<order>` refuses a Taller4 order whose `sale.order.t4_terms_accepted_at` is empty;
  - on "Other", `/shop/checkout` keeps its native behaviour.

### Implementation for User Story 5

- [ ] T071 [US5] Create `controllers/t4_checkout.py`, Taller4 only (research.md R8):
  - the JSON route `/t4/checkout/details`, reusing the native `_checkout_form_validate` and `_checkout_form_save`, validating the RUT with `base_vat` for country CL, and stamping the consents (data-model.md `res.partner.t4_terms_accepted_at`, `sale.order.t4_terms_accepted_at`);
  - overrides of `/shop/checkout`, `/shop/address` and `/shop/payment` that render or redirect, calling `super()` on other websites;
  - a guard on the transaction route.
  - Register the file. This makes T069 and T070 pass.
- [ ] T072 [US5] Create `views/shop/t4_checkout.xml` (`t4_checkout`):
  - a simplified header with the steps Carro › Datos y entrega › Pago and "Compra 100% segura";
  - section 1 Tus datos: Círculo sign-in link, email, the mandatory Terms/Privacy checkbox, the optional Círculo checkbox, nombre, apellido, RUT and celular;
  - section 2 Entrega: the carriers published for the website, with inline address fields when home delivery is chosen;
  - section 3 Pago: the native `payment.checkout` provider list for the order;
  - the summary column with lines, the discount or gift-card code (website_sale_loyalty), totals and payment marks. Discounted lines show the red sale price next to the struck-through regular price (FR-019);
  - the "PAGAR $ total" button;
  - a minimal legal footer.
- [ ] T073 [US5] Create `static/src/js/t4_checkout.js`:
  - validate fields on the client;
  - when a carrier is selected, call the native `/shop/update_carrier` and refresh the summary;
  - on PAGAR: POST to `/t4/checkout/details`, show the field errors, and on success submit the native payment form;
  - block payment while the terms are unchecked (US5-1).
- [ ] T074 [P] [US5] Add `static/src/scss/shop/t4_checkout.scss` (desktop and mobile) and register the assets in `__manifest__.py`.
- [ ] T075 [US5] Upgrade, run the tests, and run quickstart checks 11 and 12 with a test provider and the "Retiro en tienda" carrier. Confirm that the "Other" website's checkout is unchanged.

**Checkpoint**: US5 works. Work-unit commit or PR slice on its own.

---

## Phase 8: User Story 6 – Círculo Taller 4 (Priority: P2)

**Goal**: registration with two separate consents, sign-in, and a back-office export.

**Independent Test**: quickstart.md check 13.

### Tests for User Story 6

- [ ] T076 [P] [US6] Write the failing test `tests/test_consents.py`:
  - signing up through the Círculo service without the terms → no user created;
  - with the terms and no opt-in → `res.partner.t4_circulo_member` true, `res.partner.t4_terms_accepted_at` set and `res.partner.t4_marketing_optin` false;
  - with the opt-in → `res.partner.t4_marketing_optin_at` set (data-model.md);
  - the export list action domain includes members and opted-in partners.

### Implementation for User Story 6

- [ ] T077 [US6] Create `controllers/t4_circulo.py` with the route `/circulo/registro` (contracts/routes.md):
  - CSRF form, signup through `res.users.signup`, writing `res.partner.t4_first_name`, `res.partner.t4_last_name`, `mobile` and the consent fields (data-model.md);
  - log the user in and redirect to `/my`;
  - re-render the form with errors on failure.
  - Register it. This makes T076 pass.
- [ ] T078 [US6] Create `views/t4_circulo_views.xml`, a back-office list "Círculo Taller 4" (menu under Website › Customers) with the columns of data-model.md (res.partner export view), filters "Acepta novedades" and "Miembro", and the standard export.
- [ ] T079 [US6] Create the Círculo form section `t4_circulo_form` in `views/pages/contacto.xml` (PDF p.20): "¡Entérate de las novedades…", 3 benefits, the "Crea tu cuenta" form with the two separate checkboxes, and "¿Ya eres parte? Inicia sesión".
- [ ] T080 [US6] Extend `migrations/16.0.2.0.0/post-migrate.py` to enable public signup for the Taller4 website only (research.md R9).
- [ ] T081 [US6] Upgrade, run the tests, and run quickstart check 13, including the export.

**Checkpoint**: US6 works. Work-unit commit.

---

## Phase 9: User Story 7 – Brand application "Sé parte" (Priority: P2)

**Goal**: the `/se-parte` page with its application form, sent by email (PDF pp. 23–24).

**Independent Test**: quickstart.md check 14 (Sé parte part).

### Tests for User Story 7

- [ ] T082 [P] [US7] Extend `tests/test_http_pages.py` (failing first): `/se-parte` returns 200 on Taller4, contains a website form whose recipient is `website.t4_contact_email` (data-model.md `website.t4_contact_email`), with required fields and a required privacy checkbox, and returns 404 on "Other".
- [ ] T082a [P] [US7] Write the failing HttpCase test `tests/test_http_forms.py`. Post a `mail.mail` website form submission with the `t4_form` marker and a different `email_to` on the Taller4 website, then check that:
  - the resulting `mail.mail` is addressed to `website.t4_contact_email` (data-model.md `website.t4_contact_email`);
  - on "Other", the same post keeps its `email_to` unchanged.

### Implementation for User Story 7

- [ ] T083 [US7] Create `views/pages/se_parte.xml` (`/se-parte`):
  - a hero with "QUIERO ESTAR EN TALLER 4" and "VER MARCAS";
  - "Nos encargamos de todo, *tú de crear*" with 6 benefit cards;
  - "Cómo funciona" in 3 steps;
  - "Cuéntanos de tu marca", a native website form sending to `mail.mail`. Fields: brand name, contact name, email, phone, Instagram, category select, the "Tienda física"/"Tienda online" checkboxes, products and the required privacy checkbox. The recipient comes from `website.t4_contact_email` (FR-030). The form includes the hidden `t4_form` marker field.
- [ ] T083a [US7] Create `controllers/t4_forms.py`, inheriting the `WebsiteForm` controller (research.md R10, recipient mechanism). On Taller4, for `mail.mail` submissions that carry `t4_form`, override `email_to` with `website.t4_contact_email` (data-model.md `website.t4_contact_email`); otherwise call `super()`. Register it in `controllers/__init__.py`. This makes T082a pass.
- [ ] T084 [P] [US7] Add `static/src/scss/pages/se_parte.scss` and register the page and its SCSS in `__manifest__.py`.
- [ ] T085 [US7] Upgrade, run the tests, submit a test application, and confirm that a `mail.mail` with all fields is queued to the test mailbox. Then, with the outgoing mail server unreachable, submit again. Confirm that the visitor still sees the confirmation and that the `mail.mail` stays in the system in exception state (spec edge case "Outgoing email fails").

**Checkpoint**: US7 works. Work-unit commit.

---

## Phase 10: User Story 8 – Our brands, About and Contact (Priority: P3)

**Goal**: rebuild `/marcas` and `/contacto` (PDF pp. 16, 18–20).

**Independent Test**: quickstart.md check 14 (contact part), plus the brands page filters.

### Tests for User Story 8

- [ ] T086 [P] [US8] Extend `tests/test_http_pages.py` (failing first):
  - `/marcas?categoria=<id>` lists only brands with products in that category;
  - each brand tile links to `/shop?marca_ids=<id>`;
  - the `/contacto` contact form has no terms checkbox (FR-026).

### Implementation for User Story 8

- [ ] T087 [US8] Update the `/marcas` route in `controllers/main.py` to use `website._t4_brands_rotated(category)` and the `categoria` parameter.
- [ ] T088 [US8] Rebuild `views/pages/marcas.xml`:
  - breadcrumb, "NUESTRAS MARCAS" and "Más de 30 marcas *en un solo lugar*" with the intro text;
  - category chips (Todas plus the top categories) and the logo grid on Warm Gray, with the brand name under each logo;
  - a "+N marcas más" tile only when it is configured;
  - the `s_t4_join_banner` snippet.
- [ ] T089 [US8] Rebuild `views/pages/contacto.xml` (`/contacto`, Nosotros y contacto):
  - hero, story, photo trio, "Lo que nos mueve" (3 values), quote, and the `s_t4_store` snippet;
  - the `t4_circulo_form` section from T079;
  - "Escríbenos" with the contact data and a native website form to `mail.mail` (nombre, correo, teléfono, asunto, mensaje), recipient `website.t4_contact_email` (data-model.md `website.t4_contact_email`), with no terms checkbox (FR-031, FR-026), and the hidden `t4_form` marker field (T083a).
- [ ] T090 [P] [US8] Update `static/src/scss/pages/marcas.scss` and `static/src/scss/pages/contacto.scss` (desktop and mobile).
- [ ] T091 [US8] Upgrade, run the tests, and review both pages against PDF pp. 16 and 18–20. Send a test contact message.

**Checkpoint**: US8 works. Work-unit commit.

---

## Phase 11: User Story 9 – Legal and help pages, footer newsletter (Priority: P3)

**Goal**: the 7 editable pages and a working footer newsletter.

**Independent Test**: quickstart.md check 15 and the newsletter scenario.

### Tests for User Story 9

- [ ] T092 [P] [US9] Write the failing test `tests/test_newsletter.py`:
  - `/t4/newsletter` without `accept_privacy` is refused;
  - with it, it creates or updates a partner by email and sets `res.partner.t4_marketing_optin` and `res.partner.t4_marketing_optin_at` (data-model.md);
  - it returns 404 on "Other".
- [ ] T093 [P] [US9] Extend `tests/test_http_pages.py` (failing first): each footer URL (contracts/routes.md pages) returns 200 on Taller4.

### Implementation for User Story 9

- [ ] T094 [US9] Add the JSON route `/t4/newsletter` to `controllers/t4_circulo.py`, using `res.partner._t4_set_marketing_optin`. Wire the footer form from T023 with a small handler in `static/src/js/t4_header.js`.
- [ ] T095 [US9] Create `data/t4_pages.xml` (noupdate) with `website.page` records for Taller4: `/terminos-y-condiciones`, `/politica-de-privacidad`, `/politica-de-cookies`, `/tratamiento-de-datos-personales`, `/despachos-y-retiro`, `/preguntas-frecuentes` and `/guia-de-tallas`, each with an editable placeholder structure in Spanish (sections to fill, no fake legal text).
- [ ] T096 [US9] Restyle `views/pages/devoluciones.xml` (`/cambios-y-devoluciones`) to the shared legal-page layout. Register the new data in `__manifest__.py`.
- [ ] T097 [US9] Upgrade, run the tests, and click every footer link (quickstart check 15).

**Checkpoint**: all stories work. Work-unit commit.

---

## Phase 12: Polish & Cross-Cutting Concerns

- [ ] T098 Rebuild `views/pages/coleccion_nuevo.xml` (`/coleccion/nuevo`) on the listing card layout from US2, with the "NUEVO" badges and 12 per page.
- [ ] T099 [P] Mobile pass at 375 px on every page in quickstart check 16. Fix the scoped SCSS under `static/src/scss/`.
- [ ] T100 [P] Placeholder sweep (SC-008, FR-036): search the rendered public pages for `XX.XXX`, `[Marca]`, `[Razón social]` and `[+56 9 XXXX XXXX]`, and replace them with data from the company or website settings.
- [ ] T101 Run the full `web_taller4` test suite and all 18 quickstart checks, plus the side-by-side screenshot review at 1440 px and 375 px against every PDF view (SC-001). Record the observed results, including any failures.
- [ ] T102 [P] Update `CLAUDE.md` (module docs):
  - the new dependencies;
  - the guard helper;
  - the snippet list;
  - the migration;
  - the routes;
  - the website settings;
  - the follow-up about the global leak in `primary_variables.scss`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none. T001 blocks every test run.
- **Foundational (Phase 2)**: depends on Setup and blocks all stories.
- **US1 to US4 (P1)**: depend on Foundational.
  - US1 should go first, because its header and footer frame the rest.
  - US2 and US3 can start after Foundational.
  - US4 needs the US1 header cart icon (T019).
- **US5 (P2)**: depends on US4 ("IR A PAGAR") and on the consent fields from T009/T010.
- **US6 (P2)**: depends on T009. Its form is placed on `/contacto`; the full page rebuild comes in US8.
- **US7 (P2)**: depends on Foundational (`t4_contact_email`).
- **US8 (P3)**: depends on US1 (`_t4_brands_rotated`, the store snippet and the join banner) and on US6 (T079).
- **US9 (P3)**: depends on US1 (the footer from T023).
- **Polish**: after the desired stories.

### Within Each Story

Tests are written first and must fail. Then models, controllers, templates, JS and SCSS, then the migration step, then upgrade and verification, then a work-unit commit.

### Shared Files (not parallel)

- `__manifest__.py`
- `controllers/main.py`
- `models/product_template.py`
- `models/website.py`
- `migrations/16.0.2.0.0/post-migrate.py`
- `tests/test_http_pages.py`
- `views/pages/contacto.xml` (T079 and T089)

Tasks that touch the same file run sequentially.

---

## Parallel Examples

```text
# Foundational
T005 tests/test_website_settings.py | T006 tests/test_http_isolation.py | T009 models/res_partner.py | T010 models/sale_order.py | T012 t4_tokens.scss

# US1 snippets (after T017 and T018)
T026 s_t4_hero | T027 s_t4_ribbon | T028 s_t4_new_arrivals | T029 s_t4_categories | T030 s_t4_shop_look | T032 s_t4_about | T033 s_t4_store | T034 s_t4_join_banner | T035 s_t4_instagram

# US2 tests
T042 test_offers.py | T043 test_search_text.py | T044 test_sales_qty.py | T045 test_http_shop.py

# US5 tests
T069 test_checkout_details.py | T070 test_http_checkout.py
```

---

## Implementation Strategy

### MVP (P1)

Setup, then Foundational, then US1, US2, US3 and US4. Validate with quickstart checks 1–10, 16 and 17. This is the browsing and cart experience: shoppers can still pay through the native checkout until US5 lands.

### Incremental Delivery

1. Foundation and US1, as a demo of the new look.
2. US2 and US3, discovery and the product page.
3. US4, the cart.
4. US5, the checkout, as its own slice.
5. US6, then US7.
6. US8 and US9.
7. Polish.

Each step ends with a work-unit commit. Push, PR and deployment remain user decisions (Constitution IV).

### Notes

- About 400 changed lines per slice is a planning heuristic, not a cap.
- Never edit `odoo/` or `addons/method_minori`.
- Record every check that fails or is skipped honestly.
