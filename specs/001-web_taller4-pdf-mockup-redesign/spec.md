# Feature Specification: Taller4 website redesign to the developer mockup (PDF)

**Feature Branch**: `001-web_taller4-pdf-mockup-redesign`

**Created**: 2026-12-15

**Status**: Draft

**Target module**: `web_taller4` (Taller4 website only; other websites on the same instance must not change)

**Input**: User description: "web_taller4: adapt the Taller4 website design to the PDF mockup 'Taller 4 · Maqueta web enviable a programadores'" (25-page PDF, December 2026: notes for the web team plus desktop and mobile views of Home, side menu, categories mega-menu, category listing, product page, add-to-cart notice, cart drawer, checkout, Our brands, About & contact, Be part of Taller 4, and mobile Home).

## Clarifications

### Session 2026-12-15

- Q: What happens to the module's existing pages (`/taller4`, `/marcas`, `/contacto`, `/devoluciones`, `/coleccion/nuevo`) and its nine `s_t4_*` snippets versus the PDF views? → A: Rebuild the existing ones to the PDF keeping their URLs (`/contacto` becomes "Nosotros y contacto"); snippets are restyled or replaced, and those the PDF does not use are removed.
- Q: How does staff mark a product as "on sale"? → A: Through a discount on the website's Odoo pricelist; when the pricelist gives the product a discount, the site shows the regular price struck through, the discounted price and the discount percentage.
- Q: Where do brand applications ("Sé parte") and "Escríbenos" contact messages go? → A: By email to a configurable mailbox (default contacto@taller4.cl) with all fields; no CRM.
- Q: Should the product page heart (wishlist) work or be removed? → A: It works: shoppers save favorites and see them from "Mi cuenta"; this adds the wishlist dependency.
- Q: Where does the "Comunidad T.4" icon lead? → A: To the ConceptStore supplier portal (brand sign-in), via a URL configurable from the website.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Shopper browses the new Home and global navigation (Priority: P1)

A visitor lands on Taller4 and sees the mockup's Home: a larger logo, a visible search bar, Comunidad T.4 / Mi cuenta / Carro icons (cart count in a red circle), a top menu LO NUEVO · CATEGORÍAS · MARCAS · OFERTAS · SÉ PARTE with the active section underlined, a "Menú" button opening a left side menu (which also holds Nosotros and Contacto), a categories mega-menu, a 3-slide hero carousel, a moving info ribbon, "Lo nuevo", "Explora por categoría", "Shop the look", a moving "Nuestras marcas" strip, "Más que una tienda colectiva", store block, "Sé parte de Taller 4" banner, Instagram strip and the new dark footer.

**Why this priority**: Header, footer and Home are seen by every visitor and frame every other page; they carry the brand change.

**Independent Test**: Open the Taller4 home on desktop and on a phone-width screen and compare section by section against PDF pages 3–9 and 25.

**Acceptance Scenarios**:

1. **Given** a visitor on Home, **When** the page loads, **Then** sections appear in this order: hero carousel, info ribbon, Lo nuevo, Explora por categoría, Shop the look, Nuestras marcas, Nosotros, Nuestra tienda, Sé parte banner, Instagram, footer; "free shipping" is not advertised anywhere.
2. **Given** the hero carousel, **When** the visitor waits or clicks the arrows/dots, **Then** it moves between 3 slides automatically and manually, and the dots show the current slide.
3. **Given** the black info ribbon and the brand-logo strip, **When** they are displayed, **Then** both scroll continuously and pause while the pointer is over them (desktop and mobile).
4. **Given** the brand-logo strip, **When** the page is reloaded, **Then** the order of brands changes so every brand gets a turn at the front.
5. **Given** the visitor clicks "Menú", **When** the side panel opens, **Then** it lists Inicio, Lo nuevo, Categorías (expandable to Mujer, Hombre, Deco, Accesorios, Beauty, Regalos), Marcas, Ofertas, Sé parte, Nosotros, Contacto, Comunidad T.4 and Mi cuenta, and closes with the X or by clicking outside.
6. **Given** the visitor opens CATEGORÍAS in the top menu, **When** the mega-menu appears, **Then** it shows the six top categories with their subcategories, a "Ver todo …" link per column, the "Servicios · Quiero estar en Taller 4" link and a "Cerrar" button.
7. **Given** a first-time visitor, **When** Home loads, **Then** a cookie notice offers "Aceptar" and "Configurar"; once answered it does not reappear on later visits.
8. **Given** the editor of the website, **When** they edit the info ribbon, **Then** they can change its messages without a developer.
9. **Given** a phone-width screen, **When** Home loads, **Then** it matches PDF page 25 (hamburger, logo, community and cart icons, full-width search, stacked hero, horizontally scrollable "Lo nuevo", 3×2 category grid, simplified footer).

---

### User Story 2 - Shopper finds products in category listings and search (Priority: P1)

A shopper opens a category (e.g. Mujer), narrows results with filters, sorts them, pages through 12 products at a time, and adds a product to the cart straight from the listing.

**Why this priority**: Product discovery is the core of a marketplace; without it the redesign does not sell.

**Independent Test**: Open `Categorías › Mujer`, apply filters, sorting and pagination, and add a product from the grid; compare against PDF pages 10–11.

**Acceptance Scenarios**:

1. **Given** a category page, **When** it loads, **Then** it shows a breadcrumb (Inicio / Categorías / Mujer), top-category tabs, subcategory chips with "Ver todo", "Mostrando 1–12 de N productos" and a sort selector.
2. **Given** the filter column, **When** the shopper selects values, **Then** results can be narrowed by model (subcategory), size, brand, color, price range and material, combinable, with a "Limpiar filtros" action.
3. **Given** the sort selector, **When** the shopper chooses an option, **Then** results order by A–Z, Z–A, price low→high, price high→low, best-selling or newest.
4. **Given** more than 12 results, **When** the shopper scrolls to the end, **Then** numbered page links (with previous/next and ellipsis) are shown and there is no "load more" button.
5. **Given** a product on sale, **When** it is listed, **Then** it shows a "-XX%" badge top-left (same style as "NUEVO") and the sale price in red next to the struck-through regular price.
6. **Given** the round cart button on a product card, **When** the shopper clicks it, **Then** the product is added without leaving the page and the notice of User Story 4 appears.
7. **Given** the search bar, **When** the shopper types "chaketa" or "anteojo" (misspelled, without accents, any case), **Then** suggestions appear while typing and results include "chaqueta" / "anteojos" products, brands and categories.
8. **Given** the brand filter, **When** it is displayed, **Then** brands follow the same rotating order as the Home strip.

---

### User Story 3 - Shopper reviews a product page (Priority: P1)

A shopper opens a product and sees breadcrumbs built from its category, an image gallery, brand, name, price, payment note, color and size selectors with a size guide link, quantity, "Agregar al carro", wishlist, pickup/delivery/secure-purchase notes, collapsible Descripción / Materiales y cuidados / Cambios y devoluciones, and "También te puede gustar".

**Why this priority**: The product page is where the buying decision happens.

**Independent Test**: Open any published product and compare against PDF page 12.

**Acceptance Scenarios**:

1. **Given** a product in subcategory "Sweaters y polerones" under "Mujer", **When** its page loads, **Then** the breadcrumb reads Inicio / Mujer / Sweaters y polerones / <product>, each level linking to its listing.
2. **Given** a product with color and size variants, **When** the shopper selects them, **Then** the selected color name is shown and unavailable combinations cannot be added.
3. **Given** the three information sections, **When** the shopper clicks a heading, **Then** it expands or collapses.

---

### User Story 4 - Shopper uses the add-to-cart notice and cart drawer (Priority: P1)

After adding a product, a bottom notice "¡Listo! Tu producto ha sido agregado al carro" with a "Ver carro" link appears and closes by itself after a few seconds. The cart icon opens a right-side drawer with each line (photo, name, brand, size, quantity +/−, Eliminar, price with sale styling), a "Retiro gratis en tienda" note, "Completa tu look" suggestions, subtotal, discounts, shipping note, estimated total, and "Seguir comprando" / "Ir a pagar" buttons.

**Why this priority**: The cart is the bridge between browsing and paying.

**Independent Test**: Add two products (one on sale) and verify notice and drawer against PDF pages 13–14.

**Acceptance Scenarios**:

1. **Given** a product was added, **When** the notice shows, **Then** it displays the product thumbnail, a progress bar, closes automatically after about 4 seconds and can be closed with X.
2. **Given** the drawer is open, **When** the shopper changes a quantity or removes a line, **Then** totals and the header cart count update without a full page reload.
3. **Given** the cart is empty, **When** the drawer opens, **Then** it shows an empty-cart message and a "Seguir comprando" action.

---

### User Story 5 - Shopper completes checkout (Priority: P2)

The shopper goes through a checkout styled as in PDF page 15: simplified header with steps (Carro › Datos y entrega › Pago) and "Compra 100% segura"; section 1 "Tus datos" (sign-in link for Círculo members, email, mandatory acceptance of Terms and Privacy policy, optional opt-in to the Círculo, name, surname, RUT, mobile); section 2 "Entrega" (free store pickup or home delivery "costo según comuna"); section 3 "Pago" (Webpay or Mercado Pago); an order summary with discount/gift-card code; and a "PAGAR $ XX.XXX" button.

**Why this priority**: Required to sell, but it builds on the existing checkout and can follow the visual layer.

**Independent Test**: Complete a test order as guest with store pickup, and another with home delivery, against PDF page 15.

**Acceptance Scenarios**:

1. **Given** a guest at checkout, **When** they try to pay without accepting Terms and Privacy policy, **Then** payment is blocked with a clear message.
2. **Given** the guest ticks "Quiero unirme al Círculo Taller 4", **When** the order is placed, **Then** the customer is recorded as a marketing-consenting Círculo member.
3. **Given** a RUT is entered, **When** it is invalid, **Then** the form shows a validation message before payment.
4. **Given** store pickup is chosen, **When** the summary updates, **Then** delivery shows "Gratis (retiro en tienda)".
5. **Given** the checkout layout, **When** it is implemented, **Then** it is a true single-page checkout: Tus datos, Entrega and Pago are filled on one page, as drawn, without navigating between separate checkout pages before payment.
6. **Given** the payment step, **When** the shopper chooses Webpay or Mercado Pago, **Then** both options are presented as drawn, and payment is processed by whatever payment method is currently enabled on the site (or a test method); connecting real Webpay and Mercado Pago payments is out of scope for this spec and handled in a separate one.

---

### User Story 6 - Customer joins Círculo Taller 4 (Priority: P2)

A visitor registers in "Círculo Taller 4" from the Nosotros & Contacto page (name, surname, email, optional mobile, password, mandatory Terms/Privacy acceptance, optional email/WhatsApp news consent) or signs in if already registered. The store can export the customer base for email and WhatsApp campaigns.

**Why this priority**: Builds the marketing base; not required to sell.

**Independent Test**: Register a new customer from the form, sign in, then export the list and confirm consents are included.

**Acceptance Scenarios**:

1. **Given** the registration form, **When** Terms/Privacy is not accepted, **Then** the account is not created.
2. **Given** a registered customer who did not tick the news opt-in, **When** the base is exported for campaigns, **Then** that customer is clearly marked as not consenting.
3. **Given** the export, **When** staff download it, **Then** it includes name, surname, email, mobile, both consent values and registration date.

---

### User Story 7 - Brand applies via "Sé parte" (Priority: P2)

A brand owner opens "Sé parte de Taller 4" (PDF pages 23–24): hero, "Nos encargamos de todo, tú de crear" six-card benefits, "Cómo funciona" 3 steps, and a "Cuéntanos de tu marca" application form (brand name, contact name, email, phone, Instagram, category, where to sell: store/online, product description, privacy acceptance).

**Why this priority**: Supply side of the marketplace; lower traffic than shopping pages.

**Independent Test**: Submit an application and confirm staff receive it with all fields.

**Acceptance Scenarios**:

1. **Given** the form, **When** it is submitted with privacy accepted and required fields filled, **Then** a confirmation is shown and staff receive the application with all fields.
2. **Given** required fields are missing or privacy is not accepted, **When** the brand submits, **Then** the form shows which fields need attention and nothing is sent.

---

### User Story 8 - Visitor reads Our brands, About and Contact (Priority: P3)

The visitor opens "Nuestras marcas" (PDF page 16: breadcrumb, headline, category chips Todas/Mujer/Hombre/Deco/Accesorios/Beauty, logo grid on warm-gray background with rotating order, "+N marcas más" tile, Sé parte banner) and "Nosotros y contacto" (PDF pages 18–20: hero, story, photo trio, "Lo que nos mueve", quote, store block, Círculo registration, "Escríbenos" contact form and contact data).

**Why this priority**: Supporting content; useful but not on the purchase path.

**Independent Test**: Open both pages and compare against the PDF; send a contact message.

**Acceptance Scenarios**:

1. **Given** "Nuestras marcas", **When** a category chip is chosen, **Then** only brands with products in that category are shown, still in rotating order; clicking a brand opens the shop filtered by that brand.
2. **Given** the contact form, **When** it is submitted, **Then** staff receive it; the form does NOT include Terms/Privacy acceptance (per mockup note 09).

---

### User Story 9 - Visitor reaches legal and help pages from the footer (Priority: P3)

The footer exposes Preguntas frecuentes, Despachos y retiro en tienda, Cambios y devoluciones, Términos y condiciones, Política de privacidad, Política de cookies and Tratamiento de datos personales, plus payment-method marks, a newsletter field with privacy checkbox, and company legal name and RUT.

**Why this priority**: Legally required before going live, but content is supplied by the client's lawyer.

**Independent Test**: Click every footer link; each opens a page with editable content.

**Acceptance Scenarios**:

1. **Given** any footer legal link, **When** clicked, **Then** a page exists and is editable from the website editor.
2. **Given** the newsletter field, **When** an email is submitted without ticking the privacy box, **Then** it is not subscribed.

### Edge Cases

- A product with no category or no brand: breadcrumb falls back to Inicio / Tienda / <product>; brand line is hidden rather than showing "[Marca]".
- A category with fewer than 12 products: no pagination is shown.
- A filter combination with no results: a "no products match" message with "Limpiar filtros".
- Search with no matches even after typo tolerance: a "no results" message with suggested categories.
- Fewer than 3 hero slides configured: carousel hides dots/arrows for missing slides; with 1 slide it does not autoplay.
- Visitor with reduced-motion preference: moving ribbon and brand strip stop animating.
- Brand logos missing: a text tile with the brand name is shown.
- Placeholders from the mockup ("$ XX.XXX", "[Marca]", phone, legal name, RUT): never displayed literally on the live site; real prices/brand come from product data and company data from configuration.
- An existing page was edited and saved from the website editor (site-specific copy): after the upgrade it must still show the new design, not the old saved copy.
- A pricelist discount expires or starts: the product leaves or enters OFERTAS and loses or gains its badge without manual action.
- A product whose variants have different discounts: the card shows the badge only if the displayed (default) variant is discounted.
- Outgoing email fails when a form is submitted: the visitor still sees the confirmation and the submission is kept so staff can retrieve it.
- A removed block is still placed on a page: the page must keep rendering without errors.
- Another website on the same instance: header, footer, shop, product, cart and checkout changes must not appear on it.

## Requirements *(mandatory)*

### Functional Requirements

**Global look & navigation**

- **FR-001**: The Taller4 site MUST use the mockup palette (Moon Rock 17-1210, hex sampled from the PDF render and pending client confirmation; Warm Gray 2C #CBC4BC, rose 9241C #F0DDD7, graphite #2A2624; red #C62828 only for the cart count and sale prices/badges) and typography (Jost, with Cormorant Garamond italic for accents).
- **FR-002**: The header MUST show a larger logo, a visible search bar with a search icon, Comunidad T.4, Mi cuenta and Carro icons, with the cart count in a red circle.
- **FR-003**: The top menu MUST contain exactly LO NUEVO · CATEGORÍAS · MARCAS · OFERTAS · SÉ PARTE; the current section MUST be marked underlined.
- **FR-004**: A "Menú" button MUST open a left side menu with the entries of User Story 1, scenario 5, including Nosotros and Contacto (which are not in the top menu).
- **FR-005**: CATEGORÍAS MUST open a mega-menu with all top categories and subcategories per the client's corrected category table (Mujer, Hombre, Deco, Accesorios, Beauty, Regalos, plus Servicios).
- **FR-006**: The footer MUST show logo and tagline, newsletter field with privacy checkbox, Tienda / Ayuda y legal / Contacto columns, payment-method marks (Webpay, Mercado Pago, "Sitio seguro"), and copyright line with legal name and RUT taken from company data.
- **FR-007**: A first-visit cookie notice MUST offer Aceptar and Configurar and remember the choice.
- **FR-008**: All pages listed in the PDF MUST have a phone-width layout; Home MUST follow PDF page 25.

**Home**

- **FR-009**: Home MUST present the sections and order of User Story 1, scenario 1, with "Lo nuevo" before "Categorías".
- **FR-010**: The hero MUST be a 3-slide carousel with autoplay, arrows and position dots.
- **FR-011**: A black info ribbon below the hero MUST scroll continuously, pause on hover, and its messages MUST be editable by the site administrator.
- **FR-012**: "Lo nuevo" MUST list products marked as new; "Ver todo lo nuevo" MUST lead to the full list.
- **FR-013**: The "Nuestras marcas" section MUST sit on a Warm Gray 2C background, scroll continuously, pause on hover, and rotate brand order on each page load.
- **FR-014**: The site MUST NOT advertise free shipping.

**Listings, search, product**

- **FR-015**: Category listings MUST provide combinable filters for model (subcategory), size, brand, color, price range and material, plus "Limpiar filtros".
- **FR-016**: Listings MUST offer sorting by A–Z, Z–A, price ascending, price descending, best-selling and newest.
- **FR-017**: Listings MUST show 12 products per page with numbered pagination and no "load more".
- **FR-018**: Each product card MUST have a quick-add cart button that adds the product without leaving the page; products with variants MUST lead the shopper to choose a variant instead of adding a wrong one.
- **FR-019**: A product is "on sale" when the website's active pricelist gives it a price lower than its regular price; the percentage MUST be computed from the regular and discounted prices (rounded to a whole number). The OFERTAS menu entry MUST list exactly the products on sale at that moment. Sale products MUST show a "-XX%" badge (same style as "NUEVO") and the struck-through regular price beside the red sale price, in cards, product page, cart drawer and checkout summary.
- **FR-020**: Search MUST ignore accents and letter case, tolerate common misspellings, and suggest products, brands and categories while typing.
- **FR-021**: Every product page and category page MUST show a breadcrumb built automatically from the product's category hierarchy, each level linking to its listing.
- **FR-022**: The product page MUST follow PDF page 12 (gallery, brand, name, price, payment note, color and size selectors, size guide link, quantity, add to cart, wishlist, service notes, three collapsible info sections, "También te puede gustar").

**Cart & checkout**

- **FR-022a**: The heart on the product page MUST add/remove the product from the shopper's favorites; signed-in shoppers MUST see their favorites from "Mi cuenta" and can add them to the cart from there. Favorites of a guest MUST be kept for the session and offered after sign-in.
- **FR-023**: After adding to cart, a notice "¡Listo! Tu producto ha sido agregado al carro" with "Ver carro" MUST appear and close by itself after a few seconds.
- **FR-024**: The cart icon MUST open a right-side drawer with the content of User Story 4, updating totals in place.
- **FR-025**: Checkout MUST collect email, name, surname, RUT and mobile; require acceptance of Terms and Privacy policy; offer optional Círculo opt-in; offer store pickup (free) or home delivery (cost by comuna); offer Webpay and Mercado Pago; show an order summary with discount/gift-card code.
- **FR-025a**: Checkout MUST be a single page containing the three sections (Tus datos, Entrega, Pago) and the order summary; the shopper MUST be able to complete all three and pay without moving to another checkout page.
- **FR-026**: Acceptance of Terms/Privacy/data use MUST be requested only at Círculo registration or, for guests, at checkout; it MUST NOT be on the contact form.

**Community & forms**

- **FR-027**: Visitors MUST be able to register in Círculo Taller 4 with name, surname, email, optional mobile and password, with two separate consents: Terms/Privacy (mandatory) and news by email/WhatsApp (optional); registered customers MUST be able to sign in.
- **FR-028**: Staff MUST be able to export the customer base with both consent values for email and WhatsApp campaigns.
- **FR-029**: The Comunidad T.4 icon (header and side menu) MUST open the ConceptStore supplier portal sign-in for brands; its URL MUST be configurable by the site administrator without code changes. While no URL is configured, the icon MUST be hidden.
- **FR-030**: The "Sé parte" page MUST provide the brand application form of User Story 7 and send each submission by email, with all fields, to a configurable mailbox (default contacto@taller4.cl).
- **FR-031**: The "Nosotros y contacto" page MUST provide the "Escríbenos" contact form and contact data, and send each message by email to the same configurable mailbox. Neither form creates CRM records.
- **FR-032**: The "Nuestras marcas" page MUST filter brands by top category and use the same rotating order as the Home strip.

**Legal pages & scoping**

- **FR-033**: The site MUST provide editable pages: Términos y condiciones, Política de privacidad, Política de cookies, Tratamiento de datos personales, Cambios y devoluciones, Despachos y retiro, Preguntas frecuentes.
- **FR-034**: All changes MUST apply only to the Taller4 website; other websites sharing the instance MUST look and behave exactly as before.
- **FR-035**: Existing pages MUST be rebuilt to the PDF on their current URLs (`/taller4` Home, `/marcas` Nuestras marcas, `/contacto` Nosotros y contacto, `/devoluciones` Cambios y devoluciones, `/coleccion/nuevo` Lo nuevo); no old-design page may remain reachable from menus. Home sections MUST remain editable drag-and-drop blocks; existing blocks are restyled or replaced, and blocks not used by the PDF are removed from the editor panel.
- **FR-036**: Mockup placeholders ("$ XX.XXX", "[Marca]", "[+56 9 XXXX XXXX]", "[Razón social]", "RUT [XX.XXX.XXX-X]") MUST be replaced by real data or configurable fields, never shown literally.

### Key Entities

- **Category**: two-level hierarchy (top category → subcategory) driving mega-menu, side menu, tabs, chips and breadcrumbs.
- **Brand**: name, logo, the categories it sells in; shown in strip, brand page and filters with rotating order.
- **Product**: name, brand, category, images, regular price, discounted price from the website pricelist (when a discount applies), "new" marker, variant attributes (color, size, material), descriptive sections.
- **Favorite**: a product saved by a shopper (signed-in customer or guest session), shown in "Mi cuenta".
- **Info ribbon message**: short text with an icon, editable by the administrator.
- **Círculo member (customer)**: name, surname, email, mobile, Terms/Privacy acceptance and date, marketing consent (email/WhatsApp) and date.
- **Brand application**: brand name, contact name, email, phone, Instagram, category, channels (store/online), product description, privacy acceptance, submission date.
- **Contact message**: name, email, phone, subject, message.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Side-by-side review against the PDF shows every section of the 13 designed views present on the Taller4 site on desktop, and Home matches the mobile view; reviewer sign-off with no missing section.
- **SC-002**: A first-time shopper can go from Home to a paid test order in under 3 minutes using store pickup.
- **SC-003**: 9 of 10 test searches with a typo or missing accent (e.g. "chaketa", "anteojo", "ceramica") return the intended products on the first results page.
- **SC-004**: Adding a product from a listing gives visible confirmation in under 1 second without leaving the page.
- **SC-005**: Over 10 reloads of Home, at least 5 different brands appear in the first position of the brand strip.
- **SC-006**: Zero visual or behavioral changes are detected on every other website of the instance (header, footer, shop, product, cart, checkout).
- **SC-007**: 100% of Círculo registrations and guest orders have a recorded Terms/Privacy acceptance; the exported base distinguishes consenting and non-consenting customers with no blanks.
- **SC-008**: No mockup placeholder text is visible on any public page.

## Assumptions

- Scope is the `web_taller4` module and the Taller4 website only; the existing guard convention (Taller4-only rendering) stays in force.
- Brand data keeps coming from the existing brand model of `method_minori` (already an undeclared runtime dependency of this module); declaring it is a plan-level decision.
- The existing static mockup folder (`PaginaTaller4/`) is superseded as visual reference by this PDF.
- Final photos, slide images, category images and brand logos are supplied by the client; the mockup images may be used temporarily on a test database only.
- Color, size and material filters rely on product variant attributes being loaded in the catalog; loading catalog data is out of scope.
- "Nuevo" products are those already flagged as new by the module's existing ribbon type.
- "Comunidad T.4" points to the existing ConceptStore supplier portal; changes to that portal and building a new brand portal are out of scope.
- "Ver looks" (Shop the look) and "Completa tu look" use products curated by staff (e.g. accessory/related products already configured); a dedicated looks builder is out of scope.
- Real Webpay and Mercado Pago payment integrations (contracts, credentials, connection and testing) are out of scope; this spec delivers their presentation in checkout and footer, and a follow-up spec wires them.
- Favorites use Odoo's standard wishlist capability, which becomes a declared dependency of the module; its "Mis favoritos" page is styled to the PDF look since the PDF does not draw it.
- Shipping cost by comuna uses the site's existing delivery configuration; rate tables are entered by the client.
- Legal page texts are provided by the client after review by a lawyer (Ley del Consumidor and personal-data laws); this spec delivers editable pages with placeholder structure.
- UI copy stays in Spanish (es_CL), per the module's convention; this spec document is in English per the workspace constitution.
- Development and verification run on a local test database; any deployment to a production server is a separate, explicitly authorized step.
