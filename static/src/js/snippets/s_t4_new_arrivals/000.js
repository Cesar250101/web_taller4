/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";

/**
 * Quick-add button of the Home "Lo nuevo" cards (FR-018). Only single-variant
 * products get a button (products with variants link to their page), so the
 * product is added without leaving the page through the native JSON route.
 */
publicWidget.registry.T4NewArrivalsQuickAdd = publicWidget.Widget.extend({
    selector: ".s_t4_new_arrivals",
    events: {
        "click button.t4-quick-add[data-product-id]": "_onQuickAdd",
    },

    async _onQuickAdd(ev) {
        ev.preventDefault();
        const button = ev.currentTarget;
        if (button.disabled) {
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

export default publicWidget.registry.T4NewArrivalsQuickAdd;
