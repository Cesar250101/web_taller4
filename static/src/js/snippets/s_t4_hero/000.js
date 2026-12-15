/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";

const AUTOPLAY_INTERVAL = 6000;

/**
 * Taller4 hero carousel (FR-010). Autoplay, arrows and dots.
 *
 * Edge cases (spec): dots without a matching slide are hidden; with a single
 * slide the controls are hidden and there is no autoplay. In edit mode the
 * arrows and dots still work so every slide can be edited, but nothing
 * moves on its own.
 */
publicWidget.registry.sT4Hero = publicWidget.Widget.extend({
    selector: ".s_t4_hero",
    disabledInEditableMode: false,
    events: {
        "click [data-hero-prev]": "_onPrev",
        "click [data-hero-next]": "_onNext",
        "click [data-hero-dot]": "_onDot",
    },

    start() {
        this._slides = Array.from(this.el.querySelectorAll(".t4-hero-slide"));
        this._dots = Array.from(this.el.querySelectorAll(".t4-hero-dot"));
        this._total = this._slides.length;
        this._current = Math.max(0, this._slides.findIndex((s) => s.classList.contains("active")));
        this._dots.forEach((dot, index) => dot.classList.toggle("d-none", index >= this._total));
        const controls = this.el.querySelector(".t4-hero-controls");
        if (controls) {
            controls.classList.toggle("d-none", this._total <= 1);
        }
        if (this._total) {
            this._goTo(this._current);
        }
        this._startAutoplay();
        return this._super(...arguments);
    },

    destroy() {
        this._stopAutoplay();
        this._super(...arguments);
    },

    _goTo(index) {
        if (!this._total) {
            return;
        }
        this._current = (index + this._total) % this._total;
        this._slides.forEach((slide, i) => slide.classList.toggle("active", i === this._current));
        this._dots.forEach((dot, i) => {
            dot.classList.toggle("active", i === this._current);
            dot.setAttribute("aria-selected", i === this._current ? "true" : "false");
        });
    },

    _onPrev(ev) {
        ev.preventDefault();
        this._goTo(this._current - 1);
        this._startAutoplay();
    },

    _onNext(ev) {
        ev.preventDefault();
        this._goTo(this._current + 1);
        this._startAutoplay();
    },

    _onDot(ev) {
        ev.preventDefault();
        this._goTo(parseInt(ev.currentTarget.dataset.heroDot, 10));
        this._startAutoplay();
    },

    _startAutoplay() {
        this._stopAutoplay();
        if (this.editableMode || this._total <= 1) {
            return;
        }
        this._timer = setInterval(() => this._goTo(this._current + 1), AUTOPLAY_INTERVAL);
    },

    _stopAutoplay() {
        if (this._timer) {
            clearInterval(this._timer);
            this._timer = null;
        }
    },
});

export default publicWidget.registry.sT4Hero;
