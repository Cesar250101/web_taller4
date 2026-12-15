/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";

/**
 * Taller4 product listing (US2, views/shop/t4_products.xml):
 * - a change in the "Filtrar por" form submits it (GET);
 * - the sort selector navigates to the URL of the chosen option;
 * - "Ver todas (N)" shows the brands hidden after the first ones;
 * - the round button of single-variant cards adds the product without
 *   leaving the page (FR-018); cards with variants link to their page.
 */
publicWidget.registry.T4ShopListing = publicWidget.Widget.extend({
    selector: ".t4-shop",
    events: {
        "change .t4-filter-form input": "_onFilterChange",
        "change .t4-sort-select": "_onSortChange",
        "click .t4-filter-more": "_onShowAllBrands",
        "click button.t4-quick-add[data-product-id]": "_onQuickAdd",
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

    async _onQuickAdd(ev) {
        ev.preventDefault();
        const button = ev.currentTarget;
        if (this.editableMode || button.disabled) {
            return;
        }
        button.disabled = true;
        try {
            const data = await this._rpc({
                route: "/shop/cart/update_json",
                params: {
                    product_id: parseInt(button.dataset.productId, 10),
                    add_qty: 1,
                    display: false,
                },
            });
            document.querySelectorAll(".my_cart_quantity").forEach((el) => {
                el.textContent = data.cart_quantity || "";
                el.classList.toggle("d-none", !data.cart_quantity);
            });
            button.classList.add("t4-quick-add-done");
        } finally {
            button.disabled = false;
        }
    },
});

export default publicWidget.registry.T4ShopListing;
