/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";
import VariantMixin from "sale.VariantMixin";

const WISHLIST_STORAGE_KEY = "website_sale_wishlist_product_ids";

/**
 * Taller4 product page (US3, views/shop/t4_product.xml). The native
 * WebsiteSale widget keeps handling combinations, prices, images and the
 * cart; this widget only:
 * - shows the selected color name beside the color swatches;
 * - refreshes the "-XX%" badge and the red price when the variant changes;
 * - toggles the favorites heart (native add route, Taller4 remove route).
 */
publicWidget.registry.T4ProductPage = publicWidget.Widget.extend({
    selector: ".t4-product-page",
    events: {
        "change .js_main_product input.js_variant_change": "_onVariantInputChange",
        "change .js_main_product input.product_id": "_onProductChange",
        "click .t4-wish-toggle": "_onWishClick",
    },

    start() {
        this._t4PlaceColorName();
        this._t4UpdateColorName();
        this._t4UpdateWishState();
        return this._super(...arguments);
    },

    //--------------------------------------------------------------------------
    // Color name
    //--------------------------------------------------------------------------

    _t4ColorLine() {
        return this.el.querySelector('.js_main_product li.variant_attribute[data-attribute_display_type="color"]');
    },

    /** Move the server-rendered color name next to the "Color" label. */
    _t4PlaceColorName() {
        const line = this._t4ColorLine();
        const selected = this.el.querySelector(".t4-color-selected");
        const name = selected && selected.querySelector(".t4-color-name");
        if (!line || !name) {
            return;
        }
        const label = line.querySelector(".attribute_name");
        (label || line).insertAdjacentElement(label ? "afterend" : "afterbegin", name);
        selected.remove();
    },

    _t4UpdateColorName() {
        const line = this._t4ColorLine();
        const name = this.el.querySelector(".t4-color-name");
        const checked = line && line.querySelector("input:checked");
        if (name && checked) {
            name.textContent = checked.dataset.value_name || "";
        }
    },

    _onVariantInputChange() {
        this._t4UpdateColorName();
    },

    //--------------------------------------------------------------------------
    // Sale badge
    //--------------------------------------------------------------------------

    /**
     * Amount shown in ``selector``. The native JS writes prices with exactly
     * the currency precision, so the digits alone give the amount whatever
     * the thousands and decimal separators are.
     */
    _t4Amount(selector) {
        const el = this.el.querySelector(`${selector} .oe_currency_value`);
        if (!el) {
            return 0;
        }
        const precisionEl = this.el.querySelector(".decimal_precision");
        const precision = precisionEl ? parseInt(precisionEl.dataset.precision, 10) || 0 : 0;
        const digits = el.textContent.replace(/\D/g, "");
        return digits ? parseInt(digits, 10) / Math.pow(10, precision) : 0;
    },

    _t4UpdateSaleBadge() {
        const regularEl = this.el.querySelector(".t4-pdp-price .oe_default_price");
        const priceEl = this.el.querySelector(".t4-pdp-price .oe_price");
        const badge = this.el.querySelector(".t4-pdp-price .t4-badge-sale");
        if (!regularEl || !priceEl || !badge) {
            return;
        }
        const regular = this._t4Amount(".t4-pdp-price .oe_default_price");
        const price = this._t4Amount(".t4-pdp-price .oe_price");
        const onSale = !regularEl.classList.contains("d-none") && regular > 0 && price < regular;
        badge.classList.toggle("d-none", !onSale);
        priceEl.classList.toggle("t4-price-sale", onSale);
        if (onSale) {
            badge.textContent = `-${Math.floor((regular - price) / regular * 100 + 0.5)}%`;
        }
    },

    _onProductChange() {
        this._t4UpdateSaleBadge();
        this._t4UpdateWishState();
    },

    //--------------------------------------------------------------------------
    // Favorites heart (FR-022a)
    //--------------------------------------------------------------------------

    _t4WishButton() {
        return this.el.querySelector(".t4-wish-toggle");
    },

    _t4Wished() {
        const button = this._t4WishButton();
        try {
            return JSON.parse(button.dataset.t4Wished || "[]");
        } catch (error) {
            return [];
        }
    },

    _t4CurrentVariantId() {
        const input = this.el.querySelector(".js_main_product input.product_id");
        return input ? parseInt(input.value, 10) || 0 : 0;
    },

    _t4UpdateWishState() {
        const button = this._t4WishButton();
        if (!button) {
            return;
        }
        const pressed = this._t4Wished().includes(this._t4CurrentVariantId());
        button.setAttribute("aria-pressed", pressed ? "true" : "false");
        button.setAttribute("aria-label", pressed ? "Quitar de favoritos" : "Agregar a favoritos");
    },

    _t4StoreWished(productId, added) {
        let stored = [];
        try {
            stored = JSON.parse(sessionStorage.getItem(WISHLIST_STORAGE_KEY) || "[]");
            stored = stored.filter(id => id !== productId);
            if (added) {
                stored.push(productId);
            }
            sessionStorage.setItem(WISHLIST_STORAGE_KEY, JSON.stringify(stored));
        } catch (error) {
            // The favorites are kept on the server; storage is only a cache.
        }
        document.querySelectorAll(".my_wish_quantity").forEach(el => {
            el.textContent = stored.length;
        });
    },

    async _onWishClick(ev) {
        ev.preventDefault();
        const button = ev.currentTarget;
        if (this.editableMode || button.classList.contains("disabled")) {
            return;
        }
        button.classList.add("disabled");
        try {
            const form = button.closest("form");
            const templateId = form && form.querySelector(".product_template_id");
            const productId = parseInt(await VariantMixin.selectOrCreateProduct.call(
                this, $(form), this._t4CurrentVariantId(), templateId && templateId.value, false), 10);
            if (!productId) {
                return;
            }
            let wished = this._t4Wished();
            const remove = wished.includes(productId);
            await this._rpc({
                route: remove ? "/t4/wishlist/remove" : "/shop/wishlist/add",
                params: {product_id: productId},
            });
            wished = wished.filter(id => id !== productId);
            if (!remove) {
                wished.push(productId);
            }
            button.dataset.t4Wished = JSON.stringify(wished);
            this._t4StoreWished(productId, !remove);
            this._t4UpdateWishState();
        } catch (error) {
            const message = this.el.querySelector(".t4-pdp-wish-feedback");
            if (message) {
                message.textContent = "No pudimos actualizar tus favoritos. Inténtalo nuevamente.";
            }
        } finally {
            button.classList.remove("disabled");
        }
    },
});

export default publicWidget.registry.T4ProductPage;
