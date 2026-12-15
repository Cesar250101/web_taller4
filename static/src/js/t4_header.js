/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";

/**
 * Taller4 header (FR-003, FR-005): opens and closes the CATEGORÍAS
 * mega-menu (click, Escape, click outside, "Cerrar") and keeps the active
 * top-menu entry marked. The active entry is decided on the server from the
 * request path; this only fills it in when the server could not.
 */
publicWidget.registry.T4Header = publicWidget.Widget.extend({
    selector: ".t4-header",
    events: {
        "click .t4-mega-toggle": "_onToggleClick",
        "click .t4-mega-close": "_onCloseClick",
    },

    start() {
        this._onKeydown = this._onKeydown.bind(this);
        this._onDocumentClick = this._onDocumentClick.bind(this);
        document.addEventListener("keydown", this._onKeydown);
        document.addEventListener("click", this._onDocumentClick);
        this._markActive();
        return this._super(...arguments);
    },

    destroy() {
        document.removeEventListener("keydown", this._onKeydown);
        document.removeEventListener("click", this._onDocumentClick);
        this._setMegaOpen(false);
        this._super(...arguments);
    },

    //--------------------------------------------------------------------------
    // Private
    //--------------------------------------------------------------------------

    _markActive() {
        const nav = this.el.querySelector(".t4-topnav");
        if (!nav || nav.querySelector(".t4-topnav-link.active")) {
            return;
        }
        const { pathname, search } = window.location;
        const params = new URLSearchParams(search);
        let key = "";
        if (pathname.startsWith("/coleccion/nuevo")) {
            key = "nuevo";
        } else if (pathname.startsWith("/marcas")) {
            key = "marcas";
        } else if (pathname.startsWith("/se-parte")) {
            key = "se_parte";
        } else if (pathname.startsWith("/shop")) {
            key = params.get("ofertas") ? "ofertas" : "categorias";
        }
        const link = key && nav.querySelector(`[data-t4-nav="${key}"]`);
        if (link) {
            link.classList.add("active");
        }
    },

    _isMegaOpen() {
        return this.el.classList.contains("t4-mega-open");
    },

    _setMegaOpen(open) {
        const toggle = this.el.querySelector(".t4-mega-toggle");
        const menu = this.el.querySelector(".t4-mega-menu");
        this.el.classList.toggle("t4-mega-open", open);
        if (toggle) {
            toggle.setAttribute("aria-expanded", open ? "true" : "false");
        }
        if (menu) {
            menu.setAttribute("aria-hidden", open ? "false" : "true");
        }
    },

    //--------------------------------------------------------------------------
    // Handlers
    //--------------------------------------------------------------------------

    _onToggleClick(ev) {
        ev.preventDefault();
        this._setMegaOpen(!this._isMegaOpen());
    },

    _onCloseClick(ev) {
        ev.preventDefault();
        this._setMegaOpen(false);
        const toggle = this.el.querySelector(".t4-mega-toggle");
        if (toggle) {
            toggle.focus();
        }
    },

    _onKeydown(ev) {
        if (ev.key === "Escape" && this._isMegaOpen()) {
            this._setMegaOpen(false);
        }
    },

    _onDocumentClick(ev) {
        if (this._isMegaOpen() && !this.el.contains(ev.target)) {
            this._setMegaOpen(false);
        }
    },
});

export default publicWidget.registry.T4Header;
