# Research: Taller4 website redesign to the developer mockup (PDF)

**Feature**: `001-web_taller4-pdf-mockup-redesign` | **Date**: 2026-12-15

Evidence comes from the current module (`addons/web_taller4`), `addons/method_minori`, and Odoo 16 core (`odoo/addons`, read-only).

## R1. Multi-website isolation

- **Decision**: Keep the existing guard convention (`website and website.name == 'Taller4'` in QWeb, `.t4-body` as SCSS root) but centralize it in one helper method `website._t4_is_taller4()`; every new override of a global template (`website.layout`, `website_sale.*`, `portal.*`, `auth_signup.*`) renders its new markup only when the helper is true, and otherwise falls back to the original markup unchanged. Python controller overrides branch on the same helper and call `super()` for any other website.
- **Rationale**: FR-034/SC-006 require zero change on other websites. Several current inherits add classes and brand markup on every website (only CSS hides them); new work must not repeat that.
- **Alternatives considered**: a separate theme module (does not solve shared `website_sale` templates); matching by website ID (fragile across databases).
- **Pre-existing issue (not fixed here, logged)**: `primary_variables.scss` is prepended to every website's frontend bundle (Lato font, 0 radius, palette with `!default`), so it already affects other websites. Removing it would also visibly change those websites, which this spec forbids. The new palette and fonts go only into `.t4-body`-scoped tokens; `primary_variables.scss` is left untouched and a follow-up is recommended.

## R2. Dependencies to declare (Constitution II)

- **Decision**: Add to `depends`: `method_minori` (already required at runtime), `website_sale_wishlist` (Q4), `website_sale_delivery` (store pickup/home delivery carriers in the single-page checkout; pulls `delivery`, `website_sale_stock`), `website_sale_loyalty` ("Código de descuento o gift card"), `base_vat` (RUT validation).
- **Rationale**: each is used directly; the constitution forbids undeclared dependencies.
- **Impact**: `web_taller4` is not transversal; only databases where `web_taller4` is installed are affected. `method_minori` already depends on POS and `l10n_cl_dte_point_of_sale`, so declaring it makes no difference on databases where the module works today, and stops it from being installed on databases where it would fail anyway.
- **Alternatives considered**: pricelist promo code only (no gift cards, does not meet the mockup); leaving `method_minori` undeclared (violates Principle II).

### Impact on the other websites of the same database (FR-034)

Installing a module affects the whole database, and the target database may host several websites (as `clicksale` does). The plan cannot rely on "only Taller4 is affected". The impact of each dependency:

| Module | Effect on other websites | Mitigation |
|---|---|---|
| `website_sale_wishlist` | Its views `website_sale_wishlist.add_to_wishlist` (inherits `website_sale.products_item`) and `website_sale_wishlist.product_add_to_wishlist` are active by default on every website. | The post-migration creates, for every non-Taller4 website, a website-specific copy of each of these views with `active=False` (the same mechanism the website editor uses to switch an option off for one website). |
| `website_sale_loyalty` | It adds the coupon / gift-card entry to the cart and checkout of every website. | Its frontend views that inherit cart and checkout templates are switched off for each non-Taller4 website, the same way. |
| `website_sale_delivery` → `website_sale_stock` | Delivery is invisible unless carriers are published for a website. Stock availability messages appear on every website. | The `website_sale_stock` frontend views are switched off for each non-Taller4 website. No action is needed if the target database already has the module installed. |
| `base_vat` | It validates VAT numbers on partners of every company. | No new impact when `l10n_cl` is installed, because `l10n_cl` already depends on `base_vat` (`odoo/addons/l10n_cl/__manifest__.py`). |

Rules:
- The exact list of view IDs is collected at implementation time from the installed modules (views of these modules whose `inherit_id` is a `website_sale.*` or `website.*` frontend template).
- The step must be idempotent, so a second run creates no duplicates.
- Websites created after the migration are not covered; this is documented as an admin step in the module docs.
- The mitigation applies **only to modules that are new on the target database**. Switching off views of a module that was already installed would change the other websites, which already show those views, and that violates FR-034.
- Observed on the local `taller4` database (2026-12-15, T001):
  - already installed (no action): `website_sale_loyalty`, `website_sale_stock`, `base_vat`;
  - new: `website_sale_wishlist` (switch off its views on the other websites) and `website_sale_delivery`.
  - `website_sale_delivery` needs no view switch-off. The Taller4 carriers MUST be created with `website_id = Taller4`, so they never show up on the other websites' checkout.
- Other websites on that database: "My Website" (id 1) and "PJMS" (id 3).

### T051 dependency verification (2026-12-15)

- `sale_product_configurator` and `website_sale_product_configurator` were both
  already installed on the local `taller4` database. Declare the website bridge
  explicitly because the listing now imports its native modal and sale-widget
  extension. No dependency installation or new frontend view activation occurs
  on this database; other websites keep the bridge behavior they already had.
- The integration overrides the native widget only when its root has both the
  guarded `t4-shop` class and a `.t4-body` ancestor. Other pages and websites call
  `super()`. The guarded listing supplies standard cart forms and `#products_grid`
  so Odoo owns variant selection, exclusions, custom and no-variant values.
- The native secondary modal action also adds products. Taller4 instead binds
  only confirmation, so the button labeled "Cancelar" closes without adding.
  Confirmation posts the native selected-product payload to `/shop/cart/update_option`;
  simple products use `/shop/cart/update_json` with `force_create=True`.

## R3. Brands: logos, rotation, category filter, search

- **Logos**: `method_minori.marcas.marca_imagen` holds them, but the model also has commission and rent fields, so the public user is not given read access. **Decision**: a dedicated route `/t4/marca/<id>/logo` reads with `sudo()` and returns only that image (with caching headers); active brands only.
- **Rotation (FR-013, FR-032, SC-005)**: **Decision**: one helper `_t4_brands_rotated(category=None)` returns active brands with a logo, sorted by name, then rotated by a random offset chosen on each request. Every brand reaches the first position with equal probability, and the relative order stays stable. The Home strip, brand page and shop brand filter all use it.
- **Brands by category (FR-032)**: the brand model has no category link. **Decision**: derive it with one `read_group` on published `product.template` grouped by `marca_id`, filtered by `public_categ_ids child_of <top category>`.
- **Alternatives**: pure client-side shuffle (flashes and changes order after render); adding a category field on brands (that would mean editing `method_minori` and keeping the field up to date by hand).

## R4. Listing: 12 per page, sorting, filters, quick add

- **12 per page (FR-017)**: `website.shop_ppg` is a field on each website (default 20). **Decision**: set it to 12 for the Taller4 website in a post-migration script; the native numbered pager is restyled (no "load more" exists in Odoo 16).
- **Sorting (FR-016)**: core Odoo 16 offers featured, newest, name A–Z, and price ascending/descending. **Decision**: extend the sort options for Taller4 with `name desc` and "Más vendido". Best-selling needs a sortable value, but the core `sales_count` is not stored. **Decision**: a stored integer field `t4_sales_qty` on `product.template`, recomputed by a daily cron from confirmed sale order lines and POS lines of the last 90 days (a plain field written by the cron, not a `store=True` compute, so it cannot go stale through dependencies). It is justified because ordering needs SQL.
- **Filters (FR-015)**:
  - Color, size and material: native attribute filters (`attrib=`), with color shown as swatches (`display_type = color`).
  - Model (subcategory): category checkboxes that map to the native `category` plus extra subcategory ids.
  - Price ranges: mapped to the native `min_price`/`max_price` parameters.
  - Brand: the existing `marca_id` parameter becomes a multi-value `marca_ids`, and `marca_id` stays as an alias so existing links keep working.
  - All filter groups are collapsible sections with "Limpiar filtros".
- **Quick add (FR-018)**: the native "add to cart" button on product cards opens the variant configurator when a product has variants, which meets the requirement. **Decision**: restyle it as the round icon.

## R5. Sale price and percentage (FR-019, Q2)

- Odoo 16 sale/website_sale already produces this:
  - Product page: `has_discounted_price` together with `list_price`.
  - Shop grid: `base_price`.
  - Cart: `<del>` with `list_price`.
  - All of these appear only when the website pricelist has `discount_policy = 'without_discount'`.
- **Decision**: rely on these native values. Compute the percentage as `round((list_price - price) / list_price * 100)` in one helper used by the badge templates. "On sale" means `price < list_price` for the website's current pricelist. Configuration needed: set the Taller4 pricelist to show the discount (documented in quickstart).
- **OFERTAS**: **Decision**: an `ofertas=1` flag on `/shop`. The domain is pre-filtered by the products, templates and categories that have a currently valid pricelist item with a lower price, then confirmed by price evaluation. The OFERTAS menu points to `/shop?ofertas=1`.
- **Alternative rejected**: `compare_list_price` (Q2 answered pricelist).

## R6. Search tolerant to accents, case and typos (FR-020, SC-003)

- The server has `unaccent = False` (`odoo.conf`). Turning it on is a server-wide change that affects every database, so it is rejected.
- **Decision**:
  - Add a stored normalized field `t4_search_text` on `product.template`: name, brand name and category names, lowercased and accent-stripped in Python. `store=True` is justified because SQL search and trigram matching need it; it depends on name, brand and categories.
  - For Taller4, the product search detail adds this field to the searched and fuzzy fields, and the query is normalized the same way before matching.
  - The native fuzzy search ("did you mean", `pg_trgm` similarity in `website._search_with_fuzzy`) then works on accent-free words, which covers "chaketa" → "chaqueta" and "anteojo" → "anteojos".
  - Brands are added to the autocomplete by making `method_minori.marcas` searchable from `web_taller4` (`website.searchable.mixin` inherit, logo and link to `/shop?marca_ids=`).
  - Categories are already a native search type.
- **Risk**: trigram similarity thresholds might miss some misspellings. SC-003 (9 of 10 sample queries) is verified with a fixed query list in quickstart.

## R7. Add-to-cart notice and cart drawer (FR-023, FR-024)

- Local source correction (2026-12-16): this Odoo 16 build's `website_sale.utils.cartHandlerMixin` updates the navbar after the cart RPC; it has no cart notification component. **Decision**: extend the native `WebsiteSale._addToCartInPage` on Taller4 and emit `t4:cart-updated` after a successful native RPC. The listing configurator and Home quick-add emit the same event. A guarded layout widget displays "¡Listo! Tu producto ha sido agregado al carro" + "Ver carro", a progress bar and a four-second timer. "Ver carro" opens the drawer. Other websites delegate to the original method.
- Odoo 16 has no cart drawer. **Decision**:
  - A Bootstrap 5 off-canvas from the right, whose content is rendered on the server by `/t4/cart/drawer` (JSON returning HTML).
  - Quantity changes and removals use the native `/shop/cart/update_json`, then the drawer and the header count refresh.
  - "Completa tu look" uses the native accessory products of the cart lines (`_cart_accessories`).
  - "Ir a pagar" goes to the single-page checkout.

## R8. Single-page checkout (FR-025, FR-025a, Q1)

The native flow is `/shop/checkout` → `/shop/address` → `/shop/payment`, with payment through the provider form (`payment.checkout`) posting to `/shop/payment/transaction/<order>`.

**Decision**: for Taller4 only, `/shop/checkout` renders one page `t4_checkout` with three sections:

1. **Tus datos**
   - Fields: email, name, surname, RUT, mobile.
   - Mandatory Terms/Privacy checkbox and optional Círculo checkbox.
   - Sign-in link.
   - Saved through JSON `/t4/checkout/details`. That endpoint reuses the native address validation and save path (`_checkout_form_validate` / `_checkout_form_save`), validates the RUT with `base_vat` (country CL), and records consent on the order and the partner.
2. **Entrega**
   - The delivery carriers enabled for the website, saved through the native `/shop/update_carrier`.
   - "Retiro en tienda" is a carrier priced at 0. "Despacho a domicilio" is a carrier whose rates the client configures; when it is chosen, the delivery address fields appear inline.
3. **Pago**
   - The native provider list (`payment.checkout`) embedded in the same page, using whatever providers are enabled. Real Webpay and Mercado Pago are out of scope (Q2).

The "PAGAR" button first saves the data, then submits the native payment form. Server-side guards refuse the transaction if the terms were not accepted or the data are incomplete. The order summary column has the loyalty code field (native `/shop/pricelist`, or the loyalty claim route of `website_sale_loyalty`). Other websites keep the native multi-step flow.

- **Alternatives considered**: restyled multi-step checkout (rejected by Q1); a fully custom checkout without the native validation and save (too risky, Principle VII).
- **Risk**: highest of the feature. It is isolated as its own user story and phase, with an HttpCase test for "a guest without terms cannot create a transaction".

## R9. Círculo Taller 4, newsletter and consents (FR-026–FR-028, FR-006)

- **Decision**:
  - Registration goes through `auth_signup`'s signup (`res.users.signup`) from a Taller4 form posting to `/circulo/registro`.
  - Public signup is enabled for the Taller4 website only (the website-level signup setting, set in the migration).
  - New partner fields:
    - `t4_first_name`, `t4_last_name`
    - `t4_circulo_member`
    - `t4_terms_accepted_at`
    - `t4_marketing_optin`, `t4_marketing_optin_at`
  - Guest checkout writes the same fields (on the order's partner).
  - The footer newsletter creates or updates a partner with `t4_marketing_optin` (no `mass_mailing` dependency).
  - The export is a "Círculo Taller 4" list view in the back office, with filters, using the standard Odoo export (CSV/XLSX).
- **Alternative rejected**: `mass_mailing` contacts. Not needed and adds a dependency.

## R10. Forms: Sé parte and Escríbenos (FR-030, FR-031, Q3)

- **Recipient mechanism**: the native website form stores its recipient (`email_to`) statically in the form HTML, and `website/controllers/form.py` / `website/models/website_form.py` use it as submitted. On its own, that would not follow the website setting. **Decision**: inherit the `WebsiteForm` controller in `controllers/t4_forms.py`. On Taller4, when the model is `mail.mail` and the submission carries the marker field `t4_form`, the server replaces `email_to` with `website.t4_contact_email` and ignores whatever the HTML says. Changing the setting then applies at once, without editing the pages, and a recipient tampered with in the browser has no effect.
- **Decision**: use the native website form builder sending to `mail.mail`, with the recipient taken from a website setting `t4_contact_email` (default `contacto@taller4.cl`) through the mechanism above. Required fields and the privacy checkbox use native validation. The `mail.mail` record stays in the system if sending fails, which covers the related edge case. No CRM.

## R11. Header, menus, footer, cookies, settings

- **Header and footer**:
  - Override the header and footer slots of `website.layout` behind the guard.
  - The "Menú" side panel is a Bootstrap 5 off-canvas from the left.
  - The mega-menu is built from the 2-level `product.public.category` tree on the server.
  - The top-menu "active" underline is decided from the request path.
- **Cookies (FR-007)**: the native website cookie bar (website setting) restyled with "Aceptar" / "Configurar" (essential only versus all).
- **Settings without code (FR-029, FR-030)**:
  - New website fields `t4_community_url` (the Comunidad T.4 icon is hidden when empty) and `t4_contact_email`, shown in Website settings.
  - Legal name and RUT come from the website's company (`name`, `vat`).
- **Info ribbon (FR-011)**: messages live as editable text inside the ribbon snippet (website editor), so no model is needed.

## R12. Existing pages, snippets and copies edited in the website editor (Q1-clarify, Constitution III)

- **Decision**:
  - Rebuild the pages on their current URLs: `/taller4`, `/marcas`, `/contacto` (now Nosotros y contacto), `/cambios-y-devoluciones` and `/coleccion/nuevo`.
  - Add new pages: `/se-parte`, the legal pages, `/preguntas-frecuentes`, `/despachos-y-retiro` and `/guia-de-tallas`.
  - Snippet map:

    | Action | Snippets |
    |---|---|
    | Keep and restyle | `s_t4_hero` (3 slides), `s_t4_categories`, `s_t4_brands` (marquee), `s_t4_instagram` |
    | Replace | `s_t4_top_sellers` (hardcoded) → `s_t4_new_arrivals` (dynamic); `s_t4_mid_banner` → `s_t4_shop_look`; `s_t4_spotlight` → `s_t4_about` |
    | New | `s_t4_ribbon`, `s_t4_store`, `s_t4_join_banner` |
    | Remove | `s_t4_value`, `s_t4_newsletter` (moves to the footer) |

  - A version bump to `16.0.2.0.0` with a post-migration script that:
    1. sets `shop_ppg`, signup, the cookie bar and the menus (LO NUEVO, CATEGORÍAS, MARCAS, OFERTAS, SÉ PARTE);
    2. saves the HTML of each copy edited in the website editor (website-specific) of a module page view into an attachment as a backup, then deletes that copy so the new design shows (the `-u` upgrade does not update such copies, as memory notes for `web_asvetec`).
- Removed snippet HTML already placed on pages keeps rendering, because the HTML is stored inline.

## R13. Testing approach (Constitution V)

- Runnable `TransactionCase` tests cover the deterministic logic:
  - brand rotation and brands by category
  - the "on sale" percentage and the OFERTAS domain
  - the `t4_search_text` normalization
  - the `t4_sales_qty` cron
  - consent recording on signup and newsletter
  - checkout details validation (RUT, terms)
  - the website helper and the website settings
- `HttpCase` tests cover:
  - checkout refusing a transaction without terms
  - routes answering 200 on Taller4
  - another website's `/shop` and home not containing `t4-` markup (SC-006)
- Run with `--test-tags /web_taller4` on an isolated test database.
- Exception: visual fidelity to the PDF (layout, typography, mobile) has no meaningful automated RED. It is checked by a side-by-side review with the PDF pages (quickstart checklist) and screenshots.

## R14. Visual reference swap: the supplied HTML (2026-12-16)

The client replaced the visual reference: `Assets/Taller4_snippet_Odoo.html` (a
self-contained demo page with its own images, cart and checkout) supersedes the
PDF mockup for layout, copy and imagery.

- **Imagery.** The HTML's embedded base64 images are extracted once into
  `static/src/img/reference/*.webp` plus `manifest.json` (key, URL, size,
  sha256). Templates point at those static files, so the design no longer
  depends on the Odoo filestore.
- **Dynamic parts stay native.** Each Home section keeps the HTML markup, but:
  categories come from `website._t4_reference_categories()` (editorial image +
  real `/shop/category/...` URL), "Lo nuevo" from
  `website._t4_reference_products()` (`/t4/snippet/new_arrivals`), the brands
  rail from `/t4/snippet/brands`, and the header keeps
  `website.website_search_box_input`, the mega menu, the cart count and the
  account/cart links.
- **Demo behaviour is dropped.** No `data-act`, `data-form`, demo cart or
  checkout: `/t4/cart/drawer`, `/shop/cart/update_json` and
  `/shop/cart/update_option` stay the only cart paths.
- **Forms are native `s_website_form`.** The recipient is the website setting
  `t4_contact_email`; because the arch carries `t-att-action`, Odoo's
  `add_form_signature` skips the form, so the template ships
  `website_form_signature` from `website._t4_contact_form_signature()`
  (same `hmac(env, 'website_form_signature', email_to)` scheme).
- **CSS scope.** The HTML stylesheet is compiled into `t4_reference.scss`:
  every class gets a `t4r-` prefix and every rule a `.t4-body .t4-reference`
  ancestor, so it only paints on Taller4. libsass constraints found while
  compiling: Google-font fragments from stripping `@import` must not be left in
  the file, and `min(<px>, <percentage|vw>)` must be written as
  `width/ max-width` because Sass evaluates `min()` and fails on mixed units.
- **One `<h1>` per page.** Slides 2 and 3 repeat the hero headline as `<h2>`
  with the hero scale restored in CSS.
- **Test fixture caveat (local database).** Odoo's `AssetsBundle.get_attachments`
  looks bundles up with a `LIKE '/web/assets/%-<unique>/<name>'` pattern that
  also matches a per-website copy (`.../<website_id>/<name>`) sharing the same
  unique; `_pregenerate_assets_bundles` then unpacks 6 URL parts and crashes.
  Delete the per-website copies (`/web/assets/%/%/%`) before a test run; they
  are caches and are regenerated on demand.
- **Local filestore is empty.** 83,819 of 83,831 attachments have no file under
  `sessions/filestore/taller4` (7 files, 4.3 MB), so product photographs and
  brand logos answer 500 `FileNotFoundError` from `/web/image/...` and
  `/t4/marca/<id>/logo`. This is database state, not module code: the design
  images live in `static/`, but Odoo-served images need the filestore restored
  (or the images re-uploaded).

## R15. Brand logos: the artwork in `Assets/Taller4Fotos/Marcas` (2026-12-16)

Brand tiles showed only the brand name: no record in `method_minori.marcas` has
`marca_imagen` (and, per R14, the filestore cannot serve it either). The client
supplied the brand artwork, so it ships with the module instead.

- **Conversion.** `static/src/img/marcas/*.webp` (15 files) comes from
  `Assets/Taller4Fotos/Marcas/<Marca>/Logo/...`: PNG/JPG read directly, PDF/AI
  rendered with `pdftoppm` on white (this poppler build has no `-transp`), each
  trimmed of empty margins, fitted into 480x480 and saved as WebP with alpha.
- **Three files are misfiled at the source.** `Okkia/Logo/logo.png` holds the
  Zoco di Mani logo, `Zibba/Logo/logo.png` the OKKIA wordmark and
  `Zoco di Mani/Logo/logo.png` the ZIBBĀ wordmark (verified by reading the
  artwork). Each file is named after the brand its artwork shows.
- **Two folders hold product photos only** (Matilde Prado Joyas, PJMS): no logo
  is taken from them, the tile keeps the brand name.
- **Matching.** `T4_BRAND_LOGO_FILES` in `models/website.py` maps a file to the
  spellings of its brand (folder name and database name). `t4_brand_key()`
  reduces a name to its uppercase letters and digits, so `LE BOISE` matches
  "Le Boisé essences" and `ZOCODIMANI` matches "Zoco di Mani".
  `website._t4_brand_logo(brand)` returns, in order: the brand's own
  `/t4/marca/<id>/logo` when it has a `marca_imagen`, else the shipped artwork,
  else `False` so the tile renders the brand name. Off Taller4 it returns
  `False`. 14 of the 98 active brands of the local database resolve to a logo;
  "Cruz y Cruz" has artwork but no brand record, so the file is unused until the
  brand exists.
- **Also in the search box.** `_search_render_results` of
  `method_minori.marcas` keeps `/t4/marca/<id>/logo` for brands with a
  `marca_imagen` and falls back to the shipped artwork, so brand suggestions
  show a thumbnail. No website guard is needed there: the brand search detail
  is only added on Taller4 (`base_domain` is `FALSE_DOMAIN` elsewhere).
- **Version 16.0.2.0.8.** The two brand views changed arch, so the migration
  resets editor-edited copies (`_t4_reset_edited_views`) like 16.0.2.0.7.
