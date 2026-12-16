/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";
import "website_sale.website_sale";
import "@web_taller4/js/shop/t4_products";

// This Odoo 16 build uses cartHandlerMixin rather than a notification
// component. Keep its native RPC and broadcast only successful additions.
publicWidget.registry.WebsiteSale.include({
    getRedirectOption() {
        this._super(...arguments);
        if (this.el.closest(".t4-body")) {
            this.stayOnPageOption = true;
            this.forceDialog = false;
        }
    },

    _addToCartInPage(params) {
        if (!this.el.closest(".t4-body")) {
            return this._super(...arguments);
        }
        return this._rpc({
            route: "/shop/cart/update_json",
            params: {...params, force_create: true, display: false},
        }).then(data => {
            this._t4ShowWarning(data.warning);
            this.el.dispatchEvent(new CustomEvent("t4:cart-updated", {
                bubbles: true, detail: {...data, product_id: params.product_id},
            }));
            return data;
        }).catch(error => {
            this._t4ShowWarning("No pudimos agregar el producto. Inténtalo nuevamente.");
            throw error;
        });
    },
});
