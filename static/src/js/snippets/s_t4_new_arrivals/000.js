/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";

/**
 * Base widget of the Home sections whose body is loaded at view time
 * (T041b): "Lo nuevo" and "Nuestras marcas".
 *
 * The saved snippet only holds an empty `.t4-snippet-body` whose
 * `data-t4-snippet-route` names a JSON route; the other `data-*` attributes
 * are sent as params. The route returns `{html}`, injected without being
 * recorded by the editor, and the public widgets inside it (the marquee) are
 * started. On destroy the body is emptied again, which is what the website
 * editor does before saving, so rendered products or brands never end up in
 * the stored arch.
 */
export const T4SnippetBody = publicWidget.Widget.extend({
    disabledInEditableMode: false,
    bodySelector: ".t4-snippet-body[data-t4-snippet-route]",

    async willStart() {
        await this._super(...arguments);
        this.bodyEl = this.el.querySelector(this.bodySelector);
        this.bodyHtml = "";
        if (!this.bodyEl) {
            return;
        }
        const { t4SnippetRoute, ...params } = this.bodyEl.dataset;
        try {
            const result = await this._rpc({ route: t4SnippetRoute, params });
            this.bodyHtml = (result && result.html) || "";
        } catch {
            // The section keeps its heading and links; nothing else to show.
            this.bodyHtml = "";
        }
    },

    start() {
        if (this.bodyEl && this.bodyHtml) {
            this._withoutEditorObserver(() => {
                this.bodyEl.innerHTML = this.bodyHtml;
            });
            this.trigger_up("widgets_start_request", {
                $target: $(this.bodyEl),
                editableMode: this.editableMode,
            });
        }
        return this._super(...arguments);
    },

    destroy() {
        if (this.bodyEl) {
            this.trigger_up("widgets_stop_request", { $target: $(this.bodyEl) });
            this._withoutEditorObserver(() => {
                this.bodyEl.replaceChildren();
            });
        }
        this._super(...arguments);
    },

    /**
     * Runs a DOM change that the website editor must not record as a user
     * edit (same approach as Odoo's dynamic snippets).
     */
    _withoutEditorObserver(callback) {
        const editor = this.options && this.options.wysiwyg && this.options.wysiwyg.odooEditor;
        if (editor) {
            editor.observerUnactive();
        }
        try {
            callback();
        } finally {
            if (editor) {
                editor.observerActive();
            }
        }
    },
});

/**
 * "Lo nuevo": loads the cards, plus the quick-add button of the cards
 * (FR-018). Only single-variant products get a button (products with
 * variants link to their page), so the product is added without leaving the
 * page through the native JSON route. Events are delegated from the section,
 * so they work on the injected cards.
 */
publicWidget.registry.T4NewArrivals = T4SnippetBody.extend({
    selector: ".s_t4_new_arrivals",
    events: {
        "click button.t4-quick-add[data-product-id]": "_onQuickAdd",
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
            this.el.dispatchEvent(new CustomEvent("t4:cart-updated", {
                bubbles: true, detail: {...data, product_id: Number(button.dataset.productId)},
            }));
        } finally {
            button.disabled = false;
        }
    },
});

export default publicWidget.registry.T4NewArrivals;
