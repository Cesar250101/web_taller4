from odoo.http import request
from odoo.addons.website_sale.controllers.main import WebsiteSale

# Address form fields that a store pickup takes from the company.
T4_ADDRESS_FIELDS = ('street', 'street2', 'city', 'zip', 'state_id', 'country_id')


class WebsiteSaleTaller4Pickup(WebsiteSale):
    """Shipping or store pickup on the Taller4 checkout.

    A pickup order ships to a child contact holding the company address. An
    address the customer already saved is never replaced by the store one.
    """

    @staticmethod
    def _t4_pickup_enabled():
        return request.website._t4_is_taller4()

    @staticmethod
    def _t4_store():
        return request.website.company_id.partner_id.sudo()

    def _t4_store_values(self):
        store = self._t4_store()
        return {
            'street': store.street or '',
            'street2': store.street2 or '',
            'city': store.city or '',
            'zip': store.zip or '',
            'state_id': str(store.state_id.id or ''),
            'country_id': str(store.country_id.id or ''),
        }

    def _t4_apply_delivery(self, order, method):
        order = order.sudo()
        customer = order.partner_id.commercial_partner_id
        if method == 'pickup':
            Partner = request.env['res.partner'].sudo()
            pickup = Partner.search([
                ('parent_id', '=', customer.id), ('t4_is_pickup', '=', True)], limit=1)
            store = self._t4_store()
            values = {
                'name': 'Retiro en tienda', 'type': 'delivery', 'parent_id': customer.id,
                't4_is_pickup': True, 'phone': order.partner_id.phone,
                'street': store.street, 'street2': store.street2, 'city': store.city,
                'zip': store.zip, 'state_id': store.state_id.id,
                'country_id': store.country_id.id,
            }
            if pickup:
                pickup.write(values)
            else:
                pickup = Partner.with_context(tracking_disable=True).create(values)
            order.partner_shipping_id = pickup
        elif order.partner_shipping_id.t4_is_pickup:
            order.partner_shipping_id = order.partner_id
        order.t4_delivery_method = method

    def address(self, **kw):
        method = kw.pop('t4_delivery', None)
        if method not in ('shipping', 'pickup') or not self._t4_pickup_enabled() \
                or request.httprequest.method != 'POST':
            return super().address(**kw)
        if method == 'pickup':
            kw.update(self._t4_store_values(), use_same='1')
        request.t4_delivery = method
        request.t4_address_saved = False
        response = super().address(**kw)
        if request.t4_address_saved:
            self._t4_apply_delivery(request.website.sale_get_order(), method)
        return response

    def _checkout_form_save(self, mode, checkout, all_values):
        if getattr(request, 't4_delivery', None) == 'pickup' and mode == ('edit', 'billing'):
            partner = request.website.sale_get_order().partner_id
            if partner.sudo().street:
                checkout = {k: v for k, v in checkout.items() if k not in T4_ADDRESS_FIELDS}
        result = super()._checkout_form_save(mode, checkout, all_values)
        request.t4_address_saved = isinstance(result, int)
        return result

    def checkout_values(self, **kw):
        if self._t4_pickup_enabled():
            order = request.website.sale_get_order()
            method = kw.get('t4_delivery')
            if method in ('shipping', 'pickup'):
                self._t4_apply_delivery(order, method)
            elif 'use_billing' in kw or kw.get('partner_id'):
                # Picking an address card decides the method.
                chosen = order.partner_id if 'use_billing' in kw \
                    else request.env['res.partner'].sudo().browse(int(kw['partner_id']))
                order.sudo().t4_delivery_method = \
                    'pickup' if chosen.t4_is_pickup else 'shipping'
        return super().checkout_values(**kw)

    def _get_country_related_render_values(self, kw, render_values):
        values = super()._get_country_related_render_values(kw, render_values)
        if self._t4_pickup_enabled() and render_values['mode'][1] == 'billing':
            order = render_values['website_sale_order']
            values['t4_store'] = self._t4_store()
            values['t4_delivery'] = kw.get('t4_delivery') \
                or getattr(request, 't4_delivery', None) \
                or order.sudo().t4_delivery_method or 'shipping'
        return values
