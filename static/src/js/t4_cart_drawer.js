/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";

publicWidget.registry.T4CartDrawer = publicWidget.Widget.extend({
    selector: ".t4-body",
    events: {
        "click .t4-cart-link, .t4-view-cart": "_onOpen",
        "click .t4-cart-step, .t4-cart-remove": "_onQuantity",
        "click .t4-notice-close": "_closeNotice",
        "t4:cart-updated": "_onAdded",
    },

    destroy() {
        clearTimeout(this._noticeTimer);
        return this._super(...arguments);
    },

    _count(quantity) {
        this.el.querySelectorAll(".my_cart_quantity").forEach(el => {
            el.textContent = quantity || "";
            el.classList.toggle("d-none", !quantity);
        });
        this.el.querySelectorAll(".t4-drawer-count").forEach(el => {
            el.textContent = quantity || 0;
        });
        try {
            sessionStorage.setItem("website_sale_cart_quantity", quantity || 0);
        } catch (error) {
            // The server remains the source of cart state.
        }
    },

    async _refresh() {
        const data = await this._rpc({route: "/t4/cart/drawer", params: {}});
        this.el.querySelector(".t4-cart-content").innerHTML = data.html;
        this._count(data.cart_quantity);
    },

    async _onOpen(ev) {
        if (this.editableMode) {
            return;
        }
        ev.preventDefault();
        this._closeNotice();
        const drawer = this.$("#t4_cart_drawer");
        drawer.offcanvas("show");
        try {
            await this._refresh();
        } catch (error) {
            this.el.querySelector(".t4-cart-content").textContent =
                "No pudimos cargar tu carro. Cierra y vuelve a intentarlo.";
        }
    },

    async _onQuantity(ev) {
        ev.preventDefault();
        if (this._updating) {
            return;
        }
        const button = ev.currentTarget;
        const line = button.closest("[data-line-id]");
        const quantity = button.classList.contains("t4-cart-remove") ? 0 :
            Math.max(0, Number(line.dataset.quantity) + Number(button.dataset.step));
        this._updating = true;
        this.$(".t4-cart-step, .t4-cart-remove").prop("disabled", true);
        const feedback = this.el.querySelector(".t4-cart-error");
        feedback.textContent = "";
        try {
            const data = await this._rpc({route: "/shop/cart/update_json", params: {
                product_id: Number(line.dataset.productId), line_id: Number(line.dataset.lineId),
                set_qty: quantity, display: false,
            }});
            await this._refresh();
            feedback.textContent = data.warning || "";
        } catch (error) {
            feedback.textContent = "No pudimos actualizar tu carro. Inténtalo nuevamente.";
        } finally {
            this._updating = false;
            this.$(".t4-cart-step, .t4-cart-remove").prop("disabled", false);
        }
    },

    _closeNotice() {
        clearTimeout(this._noticeTimer);
        const notice = this.el.querySelector(".t4-cart-notice");
        if (notice) {
            notice.hidden = true;
        }
    },

    _onAdded(ev) {
        const data = ev.originalEvent ? ev.originalEvent.detail : ev.detail;
        if (!data) {
            return;
        }
        this._count(data.cart_quantity);
        if (!data.cart_quantity || data.warning) {
            return;
        }
        this._closeNotice();
        const notice = this.el.querySelector(".t4-cart-notice");
        const productId = data.product_id || (data.products && data.products[0].product_id);
        const image = notice.querySelector("img");
        image.hidden = !productId;
        if (productId) {
            image.src = `/web/image/product.product/${Number(productId)}/image_128`;
        }
        notice.hidden = false;
        // Restart the four-second progress animation for repeated additions.
        const progress = notice.querySelector(".t4-notice-progress");
        progress.style.animation = "none";
        void progress.offsetWidth;
        progress.style.animation = "";
        this._noticeTimer = setTimeout(() => this._closeNotice(), 4000);
    },
});
