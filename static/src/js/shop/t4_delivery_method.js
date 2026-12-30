/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";

// Store pickup fills the address form with the company address and locks it.
// The server applies the same address, so this is only what the customer sees.
publicWidget.registry.T4DeliveryMethod = publicWidget.Widget.extend({
    selector: "form.checkout_autoformat:has(.t4-delivery-method)",
    events: {"change input[name='t4_delivery']": "_onChangeMethod"},

    start() {
        this._typed = null;
        this._apply();
        return this._super(...arguments);
    },

    _onChangeMethod() {
        this._apply();
    },

    _apply() {
        const box = this.el.querySelector(".t4-delivery-method");
        const pickup = this.el.querySelector("input[name='t4_delivery']:checked").value === "pickup";
        const store = {
            country_id: box.dataset.countryId,
            state_id: box.dataset.stateId,
            street: box.dataset.street,
            city: box.dataset.city,
            zip: box.dataset.zip,
        };
        const fields = Object.keys(store)
            .map(name => this.el.querySelector(`[name='${name}']`))
            .filter(Boolean);
        if (pickup) {
            this._typed = this._typed || new Map(fields.map(field => [field, field.value]));
            fields.forEach(field => this._set(field, store[field.name]));
        } else if (this._typed) {
            fields.forEach(field => this._set(field, this._typed.get(field)));
            this._typed = null;
        }
        fields.forEach(field => {
            field.readOnly = pickup;
            field.classList.toggle("t4-locked", pickup);
            field.tabIndex = pickup ? -1 : 0;
        });
    },

    _set(field, value) {
        if (field.value !== value) {
            field.value = value;
            if (field.name === "country_id") {
                $(field).trigger("change");
            }
        }
    },
});
