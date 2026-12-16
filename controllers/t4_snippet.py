from odoo import http
from odoo.http import request

NEW_ARRIVALS_DEFAULT = 4
NEW_ARRIVALS_MAX = 12


class T4SnippetController(http.Controller):
    """Bodies of the Home sections whose content changes over time (T041b,
    contracts/routes.md). The snippets only store an empty shell; their
    publicWidget fills it from these routes, so a Home saved in the website
    editor never freezes products or brands."""

    @staticmethod
    def _t4_check_website():
        website = request.website
        if not website or not website._t4_is_taller4():
            raise request.not_found()
        return website

    @http.route('/t4/snippet/new_arrivals', type='json', auth='public', website=True)
    def t4_snippet_new_arrivals(self, limit=NEW_ARRIVALS_DEFAULT, fallback=None, **kwargs):
        website = self._t4_check_website()
        try:
            limit = int(limit)
        except (TypeError, ValueError):
            limit = NEW_ARRIVALS_DEFAULT
        limit = max(1, min(limit, NEW_ARRIVALS_MAX))
        html = request.env['ir.ui.view']._render_template(
            'web_taller4.s_t4_new_arrivals_items', {
                'website': website,
                't4_products': website._t4_reference_products(limit)
                    if fallback == 'latest' else website._t4_new_arrivals(limit),
            })
        return {'html': html}

    @http.route('/t4/snippet/brands', type='json', auth='public', website=True)
    def t4_snippet_brands(self, **kwargs):
        website = self._t4_check_website()
        html = request.env['ir.ui.view']._render_template(
            'web_taller4.s_t4_brands_items', {
                'website': website,
                't4_brands': website._t4_brands_rotated(require_logo=True).filtered(
                    lambda brand: bool(brand.marca_imagen)),
            })
        return {'html': html}
