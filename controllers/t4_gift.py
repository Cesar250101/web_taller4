from odoo import http
from odoo.http import request


class T4Gift(http.Controller):

    @http.route('/shop/t4/gift', type='http', auth='public', methods=['POST'],
                website=True, sitemap=False)
    def t4_gift(self, t4_is_gift=None, **kw):
        """Mark the current cart as a gift. An unchecked box is not submitted."""
        if request.website._t4_is_taller4():
            order = request.website.sale_get_order()
            if order:
                order.sudo().t4_is_gift = bool(t4_is_gift)
        return request.redirect('/shop/cart')
