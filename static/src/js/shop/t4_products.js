/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";
import ajax from "web.ajax";
import { OptionalProductsModal } from "@sale_product_configurator/js/product_configurator_modal";
import "website_sale_options.website_sale";

/**
 * Taller4 product listing (US2, views/shop/t4_products.xml):
 * - a change in the "Filtrar por" form submits it (GET);
 * - the sort selector navigates to the URL of the chosen option;
 * - "Ver todas (N)" shows the brands hidden after the first ones;
 * Native WebsiteSale handles the product forms and variant configurator.
 */
publicWidget.registry.T4ShopListing = publicWidget.Widget.extend({
    selector: ".t4-shop",
    events: {
        "change .t4-filter-form input": "_onFilterChange",
        "change .t4-sort-select": "_onSortChange",
        "click .t4-filter-more": "_onShowAllBrands",
    },

    _onFilterChange(ev) {
        const form = ev.currentTarget.form;
        if (this.editableMode || !form) {
            return;
        }
        this.el.classList.add("t4-shop-loading");
        form.submit();
    },

    _onSortChange(ev) {
        if (this.editableMode || !ev.currentTarget.value) {
            return;
        }
        this.el.classList.add("t4-shop-loading");
        window.location.assign(ev.currentTarget.value);
    },

    _onShowAllBrands(ev) {
        const group = ev.currentTarget.closest(".t4-filter-brands");
        if (group) {
            group.classList.add("t4-show-all");
        }
        ev.currentTarget.remove();
    },

});

// Share the native chooser on Taller4 listings and product pages. Native
// variant selection, exclusions, dynamic variants and custom values stay in Odoo.
publicWidget.registry.WebsiteSale.include({
    _t4IsListing() {
        return this.el.classList.contains("t4-shop") && Boolean(this.el.closest(".t4-body"));
    },

    getRedirectOption() {
        this._super(...arguments);
        if (this._t4IsListing()) {
            this.stayOnPageOption = true;
            this.forceDialog = false;
        }
    },

    _onProductReady() {
        if (!this._t4IsListing() && !this.el.closest(".t4-body")) {
            return this._super(...arguments);
        }
        const modal = new OptionalProductsModal(this.$form, {
            rootProduct: this.rootProduct,
            isWebsite: true,
            context: this._getContext(),
            forceDialog: this.$form.attr("data-t4-configure") === "1",
            title: "Elige tus opciones",
            okButtonText: "AGREGAR AL CARRO",
            cancelButtonText: "Cancelar",
        });
        this.optionalProductsModal = modal;
        modal.on("options_empty", this, this._submitForm);
        modal.on("confirm", this, () => this._t4SubmitConfigured(modal));
        // The native "back" action adds the product too; here Cancel only closes.
        modal.open();
        return modal.opened();
    },

    async _t4SubmitConfigured(modal) {
        try {
            const products = await modal.getAndCreateSelectedProducts();
            const quantity = await ajax.post("/shop/cart/update_option", {
                product_and_options: JSON.stringify(products),
            });
            this._t4UpdateCart({cart_quantity: Number(quantity), products});
        } catch (error) {
            this._t4ShowWarning("No pudimos agregar el producto. Inténtalo nuevamente.");
        }
    },

    _addToCartInPage(params) {
        if (!this._t4IsListing()) {
            return this._super(...arguments);
        }
        return this._rpc({
            route: "/shop/cart/update_json",
            params: {...params, force_create: true},
        }).then(data => {
            this._t4UpdateCart(data);
            return data;
        }).catch(error => {
            this._t4ShowWarning("No pudimos agregar el producto. Inténtalo nuevamente.");
            throw error;
        });
    },

    _t4ShowWarning(message) {
        const feedback = this.el.querySelector(".t4-cart-feedback");
        if (feedback) {
            feedback.textContent = message || "";
        }
    },

    _t4UpdateCart(data) {
        const quantity = Number(data.cart_quantity) || 0;
        document.querySelectorAll(".my_cart_quantity").forEach(el => {
            el.textContent = quantity || "";
            el.classList.toggle("d-none", !quantity);
        });
        try {
            sessionStorage.setItem("website_sale_cart_quantity", quantity);
        } catch (error) {
            // Cart state is still valid when browser storage is unavailable.
        }
        this._t4ShowWarning(data.warning);
        this.el.dispatchEvent(new CustomEvent("t4:cart-updated", {bubbles: true, detail: data}));
    },
});

export default publicWidget.registry.T4ShopListing;
