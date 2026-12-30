import json

from odoo import http
from odoo.tests import tagged

from .common import T4HttpCase


@tagged('post_install', '-at_install')
class TestCheckoutPickup(T4HttpCase):
    """Delivery method on the Taller4 checkout: shipping or store pickup."""

    def setUp(self):
        super().setUp()
        self.website_other.domain = False
        self.website_taller4.domain = self.base_url()
        chile = self.env.ref('base.cl')
        self.state = self.env.ref('base.state_cl_13')
        self.store = self.website_taller4.company_id.partner_id
        self.store.write({
            'street': 'Store street 1', 'city': 'Vitacura',
            'country_id': chile.id, 'state_id': self.state.id,
        })
        self.user = self.env['res.users'].with_context(no_reset_password=True).create({
            'name': 'T4 Pickup Customer', 'login': 't4_pickup', 'password': 't4_pickup_pwd',
            'email': 'pickup@example.com',
            'groups_id': [(6, 0, [self.env.ref('base.group_portal').id])],
        })
        self.partner = self.user.partner_id
        self.partner.write({
            'street': 'Home street 2', 'city': 'Santiago', 'phone': '+56 9 1111 1111',
            'country_id': chile.id, 'state_id': self.state.id,
        })
        self.authenticate('t4_pickup', 't4_pickup_pwd')
        self.env.flush_all()
        response = self.url_open('/shop/cart/update_json', data=json.dumps({
            'jsonrpc': '2.0', 'method': 'call', 'id': 1, 'params': {
                'product_id': self.products[1].product_variant_ids[0].id,
                'add_qty': 1, 'display': False},
        }), headers={'Content-Type': 'application/json'}, timeout=90)
        self.assertNotIn('error', response.json())
        self.order = self.env['sale.order'].search(
            [('partner_id', '=', self.partner.id)], limit=1)

    def _submit_address(self, delivery):
        response = self.url_open('/shop/address', data={
            'csrf_token': http.Request.csrf_token(self),
            'submitted': '1', 'partner_id': str(self.partner.id), 'callback': '',
            'field_required': 'phone,name', 't4_delivery': delivery,
            'name': self.partner.name, 'email': self.partner.email,
            'phone': self.partner.phone, 'street': 'Typed street 3', 'city': 'Santiago',
            'country_id': str(self.partner.country_id.id), 'state_id': str(self.state.id),
        }, timeout=90)
        self.assertEqual(response.status_code, 200)
        self.order.invalidate_recordset()
        self.partner.invalidate_recordset()

    def test_address_form_offers_both_options(self):
        response = self.url_open('/shop/address?partner_id=%s' % self.partner.id, timeout=90)
        self.assertIn('value="pickup"', response.text)
        self.assertIn('data-street="Store street 1"', response.text)

    def test_pickup_ships_to_store_and_keeps_saved_address(self):
        self._submit_address('pickup')
        self.assertEqual(self.order.t4_delivery_method, 'pickup')
        self.assertEqual(self.order.partner_shipping_id.street, 'Store street 1')
        self.assertTrue(self.order.partner_shipping_id.t4_is_pickup)
        self.assertEqual(self.partner.street, 'Home street 2')

    def test_shipping_saves_the_typed_address(self):
        self._submit_address('pickup')
        self._submit_address('shipping')
        self.assertEqual(self.order.t4_delivery_method, 'shipping')
        self.assertEqual(self.order.partner_shipping_id, self.partner)
        self.assertEqual(self.partner.street, 'Typed street 3')

    def test_checkout_page_switches_method(self):
        self.url_open('/shop/checkout?t4_delivery=pickup', timeout=90)
        self.order.invalidate_recordset()
        self.assertEqual(self.order.partner_shipping_id.street, 'Store street 1')
        self.url_open('/shop/checkout?t4_delivery=shipping', timeout=90)
        self.order.invalidate_recordset()
        self.assertEqual(self.order.partner_shipping_id, self.partner)
