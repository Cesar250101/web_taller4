# Data Model: Taller4 website redesign

All changes live in `web_taller4` (inherit only; `method_minori` and Odoo core are not edited).

## website (inherit)

| Field | Type | Notes |
|---|---|---|
| `t4_community_url` | Char | Comunidad T.4 target (ConceptStore supplier portal). Empty → icon hidden (FR-029). |
| `t4_contact_email` | Char | Recipient of Sé parte / Escríbenos forms; default `contacto@taller4.cl` (FR-030/031). |

Methods: `_t4_is_taller4()` (guard, R1); `_t4_brands_rotated(category=None)` (R3).
Native fields set for Taller4 by migration: `shop_ppg = 12`, `cookies_bar = True`, website signup enabled.
Exposed in Website settings via `res.config.settings` related fields.

## product.template (inherit)

| Field | Type | Notes |
|---|---|---|
| `t4_sales_qty` | Integer, stored, indexed | Units sold (sale + POS, confirmed, last 90 days). Written by daily cron; used for "Más vendido" sort. |
| `t4_search_text` | Char, stored compute | Lowercase, accent-free `name + brand + category names`. Depends: `name`, `marca_id.name`, `public_categ_ids.complete_name`. Used for tolerant search (R6). |
| `t4_materials_care` | Html, translatable | "Materiales y cuidados" section (FR-022). |

Derived (not stored): sale percentage = `round((list_price - price) / list_price * 100)` when `price < list_price` for the website pricelist (FR-019).

## method_minori.marcas (inherit from web_taller4)

- Adds `website.searchable.mixin` behaviour for autocomplete (name, logo URL `/t4/marca/<id>/logo`, link `/shop?marca_ids=<id>`).
- No new stored fields. Brand ↔ category relation is derived from published products (R3).

## res.partner (inherit)

| Field | Type | Notes |
|---|---|---|
| `t4_first_name` | Char | Círculo / checkout first name. |
| `t4_last_name` | Char | Círculo / checkout surname. `name` stays "first last". |
| `t4_circulo_member` | Boolean | True after Círculo signup or checkout opt-in. |
| `t4_terms_accepted_at` | Datetime | Set when Terms/Privacy accepted (signup or checkout). Required for members (SC-007). |
| `t4_marketing_optin` | Boolean | News by email/WhatsApp consent (signup, checkout opt-in, footer newsletter). |
| `t4_marketing_optin_at` | Datetime | Timestamp of last opt-in change. |

Existing fields reused: `email`, `mobile`, `vat` (RUT, validated via `base_vat` with country CL).

Validation:
- Signup refused if terms not accepted (FR-027).
- Newsletter refused without privacy checkbox (US9-2).
- Export view "Círculo Taller 4": domain `t4_circulo_member = True or t4_marketing_optin = True`; columns first name, last name, email, mobile, terms date, marketing opt-in, opt-in date, create date (US6-3).

State transitions (partner consent):
`none → member (terms_at set)`; `member → member+optin` / `optin → no optin` (opt-in date updated each change).

## sale.order (inherit)

| Field | Type | Notes |
|---|---|---|
| `t4_terms_accepted_at` | Datetime | Set by single-page checkout; transaction creation refused for Taller4 orders when empty (FR-025). |

## product.ribbon (existing)

Unchanged: `tipo = 'nuevo'` keeps defining "Lo nuevo" (spec assumption).

## Non-model content

- Info ribbon messages, hero slides, Shop the look, About, Store blocks: editable snippet HTML.
- Brand applications and contact messages: `mail.mail` created by the native website form (kept on send failure).
- Favorites: native `product.wishlist` (website_sale_wishlist).
- Legal/help pages: `website.page` records, editable.
