/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";
import { T4SnippetBody } from "@web_taller4/js/snippets/s_t4_new_arrivals/000";

/**
 * "Nuestras marcas": loads the rotated brand strip at view time (T041b).
 * The marquee inside it is started by T4SnippetBody once injected.
 */
publicWidget.registry.T4Brands = T4SnippetBody.extend({
    selector: ".s_t4_brands",
});

export default publicWidget.registry.T4Brands;
