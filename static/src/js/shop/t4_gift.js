/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";

// The gift choice is saved as soon as the box changes; the cart then reloads.
publicWidget.registry.T4Gift = publicWidget.Widget.extend({
    selector: "form.t4-gift-form",
    events: {"change input[name='t4_is_gift']": "_onChangeGift"},

    _onChangeGift() {
        this.el.submit();
    },
});
