# Contract: HTTP routes and query parameters (Taller4 website)

All routes below behave as described only on the Taller4 website; on any other website they either do not exist (new routes return 404) or fall back to native behaviour (overridden routes call `super()`).

## Pages (type=http, auth=public, website=True)

| Route | Status | Content |
|---|---|---|
| `/taller4` | rebuilt | Home (FR-009). Homepage of the Taller4 website. |
| `/marcas` | rebuilt | Nuestras marcas; `?categoria=<public_categ_id>` filters brands (FR-032). |
| `/contacto` | rebuilt | Nosotros y contacto: story, Círculo signup, Escríbenos form. |
| `/coleccion/nuevo` | rebuilt | Lo nuevo listing. |
| `/cambios-y-devoluciones` | rebuilt | Legal/help page. |
| `/se-parte` | new | Brand application page (US7). |
| `/terminos-y-condiciones`, `/politica-de-privacidad`, `/politica-de-cookies`, `/tratamiento-de-datos-personales`, `/despachos-y-retiro`, `/preguntas-frecuentes`, `/guia-de-tallas` | new | Editable `website.page` records (FR-033). |

## Shop extensions (`/shop`, `/shop/category/<cat>`)

| Param | Type | Meaning |
|---|---|---|
| `marca_ids` | comma-separated ints | Brand filter, multi-select. `marca_id=<int>` kept as alias (existing links). |
| `ofertas` | `1` | Only products currently discounted by the website pricelist (FR-019). |
| `order` | string | Adds `name desc` and `t4_sales_qty desc` to native options. |
| `subcateg` | comma-separated ints | "Modelo" filter: subcategories of the current category. |
| `min_price`, `max_price`, `attrib` | native | Price ranges and color/size/material filters. |

Page size: 12 (website `shop_ppg`). Pager keeps all params above.

## JSON / asset routes

| Route | Type | Auth | Request | Response |
|---|---|---|---|---|
| `/t4/marca/<int:marca_id>/logo` | http GET | public | — | Image bytes of an active brand's logo (sudo, only `marca_imagen`); 404 otherwise. Cacheable. |
| `/t4/snippet/new_arrivals` | json | public | `{limit?: int}` (default 4, clamped 1–12) | `{"html": <"Lo nuevo" cards or empty-state text>}` rendered from `web_taller4.s_t4_new_arrivals_items` with the visitor's pricelist. Taller4 only: JSON error code 404 elsewhere. Called by the `s_t4_new_arrivals` publicWidget (T041b). |
| `/t4/snippet/brands` | json | public | `{}` | `{"html": <brand marquee, rotated per call>}` rendered from `web_taller4.s_t4_brands_items` (brands read with sudo via `_t4_brands_rotated(require_logo=False)`). Taller4 only: JSON error code 404 elsewhere. Called by the `s_t4_brands` publicWidget (T041b). |
| `/t4/cart/drawer` | json | public | `{}` | `{"html": <drawer body>, "cart_quantity": int}` |
| `/t4/checkout/details` | json | public | `{email, first_name, last_name, vat, mobile, accept_terms: bool, join_circulo: bool, street?, city?, state_id?}` | `{"ok": true}` or `{"ok": false, "errors": {field: message}}`. Saves partner/addresses on current order, stamps `t4_terms_accepted_at`. Refuses when `accept_terms` false or RUT invalid. |
| `/circulo/registro` | http POST | public, csrf | form: `first_name, last_name, email, mobile?, password, accept_terms, marketing_optin?` | Creates portal user + consents, logs in, redirects to `/my`; on error re-renders form with messages. |
| `/t4/newsletter` | json | public | `{email, accept_privacy: bool}` | `{"ok": bool, "message": str}`; refuses without privacy acceptance. |

Native routes reused unchanged: `/shop/cart/update_json`, `/shop/update_carrier`, `/shop/payment/transaction/<order_id>` (guarded: refuses Taller4 orders without `t4_terms_accepted_at`), `/shop/wishlist`, `/website/form/mail.mail`.

Listing quick-add also reuses the native
`/sale_product_configurator/show_advanced_configurator_website` JSON route and
`/shop/cart/update_option` HTTP POST. Configured selections retain custom and
no-variant values and optional-product hierarchy. Only confirmation adds them;
Cancel closes the chooser. Simple products use the JSON cart route with
`force_create=True`. The adapter updates the header count and emits
`t4:cart-updated` on its guarded listing root for the later US4 notice/drawer.

## Checkout

`/shop/checkout` on Taller4 renders the single page `t4_checkout` (sections Tus datos / Entrega / Pago + summary). `/shop/address` and `/shop/payment` on Taller4 redirect to `/shop/checkout`. Other websites: native multi-step flow.

## Template/editor contract

- Snippets available in the "Taller4" editor panel: `s_t4_hero`, `s_t4_ribbon`, `s_t4_new_arrivals`, `s_t4_categories`, `s_t4_shop_look`, `s_t4_brands`, `s_t4_about`, `s_t4_store`, `s_t4_join_banner`, `s_t4_instagram`.
- Removed from panel: `s_t4_value`, `s_t4_top_sellers`, `s_t4_newsletter`, `s_t4_mid_banner`, `s_t4_spotlight`.
- Root CSS classes `s_t4_<name>`; all styles scoped under `.t4-body`.
- `s_t4_new_arrivals` and `s_t4_brands` store only a static shell with an empty `.t4-snippet-body[data-t4-snippet-route]`; their publicWidget fills it from the JSON route above on view and empties it on destroy, so the arch saved by the website editor never holds products or brands.
