# Implementation Plan: Taller4 website redesign to the developer mockup (PDF)

**Branch**: `001-web_taller4-pdf-mockup-redesign` | **Date**: 2026-12-15 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `addons/web_taller4/specs/001-web_taller4-pdf-mockup-redesign/spec.md`

## Summary

Rebuild the Taller4 website (module `web_taller4`, Odoo 16) to match the December 2026 developer mockup PDF. The rebuild covers the new header, side menu, categories mega-menu and footer; a Home made of editable snippets; shop listings with filters, extra sort options, 12 products per page and pricelist-based sale badges; tolerant search; a product page with breadcrumbs, accordions and favorites; the add-to-cart notice and a cart drawer; a single-page checkout; Círculo Taller 4 signup with consent tracking and export; and the brands, Nosotros y contacto, Sé parte and legal pages.

The technical approach reuses native Odoo 16 mechanisms wherever they exist: pricelist discount display, fuzzy search, attribute and price filters, wishlist, delivery carriers, the payment form, the cookie bar, the website form builder and auth_signup. Taller4-only overrides sit behind a single website guard, and a `16.0.2.0.0` migration applies the website settings and resets the module pages' copies edited in the website editor. See [research.md](research.md).

## Technical Context

**Language/Version**: Python 3 (workspace `.venv`), Odoo 16 (QWeb, SCSS, publicWidget / OWL patches on the frontend, Bootstrap 5)

**Primary Dependencies**:
- Already declared: `website`, `website_sale`.
- New: `method_minori` (already used but undeclared), `website_sale_wishlist`, `website_sale_delivery`, `website_sale_loyalty`, `base_vat`.
- T051 continuation: explicitly declare `website_sale_product_configurator` to
  reuse the native chooser. Both it and `sale_product_configurator` were already
  installed on the chosen local database; see research R2 for isolation impact.

**Storage**: PostgreSQL. New fields on `website`, `product.template`, `res.partner` and `sale.order` ([data-model.md](data-model.md)).

**Testing**: Odoo `TransactionCase` and `HttpCase`, run with `--test-tags /web_taller4` on an isolated test database. Visual fidelity is checked by a side-by-side review with the PDF ([quickstart.md](quickstart.md)).

The listing cart adapter also has a standalone Node test for native delegation,
confirmation/cancellation, retaining configured values, creating an empty cart,
and visible error feedback. This tests the adapter with native dependencies
mocked; it does not replace browser checks of the native modal.

**Target Platform**: Odoo 16 server shared by several websites and companies; desktop and phone browsers.

**Project Type**: Odoo website/eCommerce addon (server-rendered pages plus small frontend widgets).

**Performance Goals**:
- Add-to-cart confirmation in under 1 s (SC-004).
- Search suggestions while typing.
- A listing page of 12 products renders without extra per-product queries for the brand, the badge or the sort order.

**Constraints**:
- No change on other websites (FR-034).
- Odoo core is read-only (IX).
- No server-wide `unaccent`.
- Payments are presentation-only (Q2).
- The spec and code artifacts are in English; UI copy is in es_CL.

**Scale/Scope**:
- One website, about 30–50 brands and a catalog of hundreds to low thousands of products.
- 13 PDF views plus 7 legal and help pages.
- 10 snippets (3 new, 3 replacing old ones, 4 restyled) and about 9 user stories.

## Constitution Check

*GATE: must pass before Phase 0 research; checked again after Phase 1 design.*

| Principle | Status | Notes |
|---|---|---|
| I. Odoo 16 conventions | PASS | ORM, inherits and xpath; `attrs`-style views (no 17+ syntax); OWL/publicWidget as in core 16. |
| II. Explicit dependencies | PASS with mitigation | `method_minori` is now declared (fixing an existing violation). The new dependencies are installed database-wide, so they reach every website on the same database. Their frontend views are switched off per website for every non-Taller4 website by the migration (research.md R2, "Impact on the other websites"). The modules that are actually new on the target database are confirmed in T001. |
| III. Safe upgrades | PASS with justification | Version bump plus a post-migration script (settings, menus, backup and reset of page copies edited in the website editor). Two `store=True` fields are justified: `t4_search_text` (SQL search, explicit depends) and `t4_sales_qty` (plain field written by a cron, needed for SQL ordering). `noupdate` data is not edited in place. New files are registered in the manifest. |
| IV. Production safety | PASS | All work and tests run on a local test database. Deployment is a separate decision that needs explicit authorization. No credentials are written in these artifacts. |
| V. Test-first where runnable | PASS | Tests are written first for the logic listed in R13. The exception for visual fidelity is stated, with a side-by-side PDF review as the check. |
| VI. Chilean localization care | PASS | RUT validation uses `base_vat` and changes no fiscal or DTE flow. Checkout does not touch invoicing or DTE. |
| VII. Minimal, reversible | PASS with note | Scope is `web_taller4` only, with no edits to `method_minori` or core. The pre-existing global leak in `primary_variables.scss` is logged as a follow-up and not changed here (changing it would alter other websites). |
| VIII. Language and commits | PASS | Artifacts are in English and the UI copy is in Spanish (the module's convention). Commits use Conventional Commits with no AI attribution. |
| IX. Core read-only | PASS | Every change is an inherit, patch or override inside `addons/web_taller4`. |

**Post-design re-check (after Phase 1)**: still PASS. The design adds no core edits and no dependencies beyond R2, and all new routes are guarded.

## Project Structure

### Documentation (this feature)

```text
addons/web_taller4/specs/001-web_taller4-pdf-mockup-redesign/
├── spec.md
├── plan.md              # this file
├── research.md          # Phase 0
├── data-model.md        # Phase 1
├── quickstart.md        # Phase 1
├── contracts/routes.md  # Phase 1
├── checklists/requirements.md
└── tasks.md             # Phase 2 (/speckit-tasks)
```

### Source Code

```text
addons/web_taller4/
├── __manifest__.py                  # version 16.0.2.0.0, new depends, data/assets
├── hooks.py                         # unchanged (install only)
├── migrations/16.0.2.0.0/post-migrate.py   # settings, menus, editor-copy backup and reset
├── controllers/
│   ├── main.py                      # /marcas, /coleccion/nuevo, WebsiteSale overrides (filters, sort, ofertas, checkout)
│   ├── t4_brand.py                  # /t4/marca/<id>/logo
│   ├── t4_cart.py                   # /t4/cart/drawer
│   ├── t4_checkout.py               # /t4/checkout/details, transaction guard
│   ├── t4_circulo.py                # /circulo/registro, /t4/newsletter
│   └── t4_forms.py                  # WebsiteForm override: recipient from website.t4_contact_email
├── models/
│   ├── product_ribbon.py            # existing
│   ├── website.py                   # guard, settings fields, brand rotation
│   ├── res_config_settings.py
│   ├── product_template.py          # t4_sales_qty, t4_search_text, t4_materials_care, search detail
│   ├── method_minori_marcas.py      # searchable mixin inherit
│   ├── res_partner.py               # consent fields
│   └── sale_order.py                # t4_terms_accepted_at
├── data/
│   ├── website_data.xml             # existing (noupdate)
│   ├── t4_cron.xml                  # t4_sales_qty cron
│   └── t4_pages.xml                 # new pages (se-parte, legal, help)
├── views/
│   ├── layout/t4_header.xml, t4_side_menu.xml, t4_mega_menu.xml, t4_footer.xml, t4_cookies.xml
│   ├── snippets/s_t4_{hero,ribbon,new_arrivals,categories,shop_look,brands,about,store,join_banner,instagram}.xml, snippets.xml
│   ├── pages/home.xml, marcas.xml, contacto.xml, coleccion_nuevo.xml, devoluciones.xml, se_parte.xml, legal_pages.xml
│   ├── shop/t4_products.xml, t4_product.xml, t4_cart_drawer.xml, t4_checkout.xml, t4_wishlist.xml
│   ├── t4_circulo_views.xml         # back-office "Círculo Taller 4" list + export
│   ├── res_config_settings_views.xml
│   └── product_ribbon_views.xml, product_template_views.xml
├── static/src/
│   ├── scss/ t4_tokens.scss (new palette/fonts, scoped), layout/, snippets/, pages/, shop/
│   └── js/ s_t4_hero/000.js, t4_header.js (side menu, mega-menu), t4_marquee.js,
│           t4_cart_drawer.js, t4_cart_notification.js (patch), t4_checkout.js
└── tests/
    ├── test_brands.py, test_offers.py, test_search_text.py, test_sales_qty.py,
    ├── test_consents.py, test_checkout_details.py
    └── test_http_isolation.py, test_http_checkout.py
```

**Structure Decision**: a single Odoo addon, keeping the module's current layout. New concerns go in separate controller, model and view files per area, to keep diffs reviewable. Removed snippets (`s_t4_value`, `s_t4_top_sellers`, `s_t4_newsletter`, `s_t4_mid_banner`, `s_t4_spotlight`) are deleted together with their SCSS and thumbnails.

## Delivery phases (input for /speckit-tasks)

1. **Foundation**: dependencies, version, guard helper, tokens and fonts, website settings, migration skeleton, the isolation test (RED).
2. **US1 (P1)**: header, side menu, mega-menu, footer, cookie bar, the Home snippets and page, brand rotation and the logo route.
3. **US2 + US3 (P1)**: listing filters, sorting, page size, sale badge and OFERTAS, tolerant search, product page, favorites.
4. **US4 (P1)**: cart notification patch and cart drawer.
5. **US5 (P2)**: single-page checkout, the highest-risk part, shipped as its own slice.
6. **US6, US7 (P2)**: Círculo signup, newsletter and export; Sé parte form.
7. **US8, US9 (P3)**: brands page, Nosotros y contacto, legal and help pages.
8. **Polish**: mobile pass, placeholder sweep (SC-008), side-by-side PDF review, quickstart run.

Each phase is a work-unit commit, or a PR slice of about 400 changed lines or less where possible. Checkout (5) is never bundled with other phases.

## Complexity Tracking

| Violation / risk | Why needed | Simpler alternative rejected because |
|---|---|---|
| Two stored fields (`t4_search_text`, `t4_sales_qty`) | SQL search and ordering cannot use non-stored values | Server-wide `unaccent` affects every database; the core `sales_count` is not sortable |
| Custom single-page checkout | Required by Q1 (true single page) | A restyled multi-step checkout was explicitly rejected by the user |
| Migration that resets copies edited in the website editor | `-u` does not update website-specific copies (III), so old designs would persist | A manual reset per database is error-prone; the HTML is backed up into an attachment before deletion |
