/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";

/**
 * Continuous horizontal scroll for `.t4-marquee` (FR-011, FR-013).
 *
 * Markup: `.t4-marquee > .t4-marquee-track > items`. The track is cloned
 * once (aria-hidden) so the CSS animation can loop seamlessly; hovering
 * pauses it (CSS). Nothing runs in edit mode, so the clone is never saved,
 * and nothing moves when the visitor prefers reduced motion.
 */
publicWidget.registry.T4Marquee = publicWidget.Widget.extend({
    selector: ".t4-marquee",

    start() {
        const reduceMotion = window.matchMedia
            && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
        const track = this.el.querySelector(".t4-marquee-track");
        if (!this.editableMode && !reduceMotion && track && track.children.length) {
            this.cloneEl = track.cloneNode(true);
            this.cloneEl.setAttribute("aria-hidden", "true");
            this.cloneEl.classList.add("t4-marquee-clone");
            this.cloneEl.querySelectorAll("a, button").forEach((el) => {
                el.setAttribute("tabindex", "-1");
            });
            track.after(this.cloneEl);
            this.el.classList.add("t4-marquee-running");
        }
        return this._super(...arguments);
    },

    destroy() {
        if (this.cloneEl) {
            this.cloneEl.remove();
            this.cloneEl = null;
        }
        this.el.classList.remove("t4-marquee-running");
        this._super(...arguments);
    },
});

export default publicWidget.registry.T4Marquee;
