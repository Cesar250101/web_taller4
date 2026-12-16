from odoo import http
from odoo.http import request


class T4CartController(http.Controller):

    @http.route('/t4/cart/drawer', type='json', auth='public', website=True)
    def cart_drawer(self):
        website = request.website
        if not website._t4_is_taller4():
            raise request.not_found()
        # Never accept an order id from the browser: sale_get_order resolves
        # the current visitor's cart and applies the native website checks.
        order = website.sale_get_order()
        lines = order.order_line.filtered(
            lambda line: not line.display_type and not line.is_delivery
        ) if order else request.env['sale.order.line']
        total = sum(lines.mapped('price_total'))
        subtotal = sum(
            line.tax_id.compute_all(
                line.price_unit, currency=order.currency_id,
                quantity=line.product_uom_qty, product=line.product_id,
                partner=order.partner_shipping_id,
            )['total_included']
            for line in lines
        )
        quantity = order.cart_quantity if order else 0
        body = request.env['ir.ui.view']._render_template(
            'web_taller4.t4_cart_drawer_body', {
                'order': order, 'cart_quantity': quantity,
                'accessories': order._cart_accessories()[:4] if order else [],
                'subtotal': subtotal, 'discount': subtotal - total,
                'estimated_total': total,
            })
        return {'html': body, 'cart_quantity': quantity}
