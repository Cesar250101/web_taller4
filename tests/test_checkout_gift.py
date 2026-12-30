import json

from odoo import http
from odoo.tests import tagged

from .common import T4HttpCase


@tagged('post_install', '-at_install')
class TestCheckoutGift(T4HttpCase):
    """Gift option on the Taller4 cart, stored on the sales order."""

    def setUp(self):
        super().setUp()
        self.website_other.domain = False
        self.website_taller4.domain = self.base_url()
        self.env['res.users'].with_context(no_reset_password=True).create({
            'name': 'T4 Gift Customer', 'login': 't4_gift', 'password': 't4_gift_pwd',
            'email': 'gift@example.com',
            'groups_id': [(6, 0, [self.env.ref('base.group_portal').id])],
        })
        self.authenticate('t4_gift', 't4_gift_pwd')
        self.env.flush_all()
        response = self.url_open('/shop/cart/update_json', data=json.dumps({
            'jsonrpc': '2.0', 'method': 'call', 'id': 1, 'params': {
                'product_id': self.products[1].product_variant_ids[0].id,
                'add_qty': 1, 'display': False},
        }), headers={'Content-Type': 'application/json'}, timeout=90)
        self.assertNotIn('error', response.json())
        self.order = self.env['sale.order'].search(
            [('partner_id.email', '=', 'gift@example.com')], limit=1)

    def _submit_gift(self, checked):
        data = {'csrf_token': http.Request.csrf_token(self)}
        if checked:
            data['t4_is_gift'] = '1'
        response = self.url_open('/shop/t4/gift', data=data, timeout=90)
        self.assertEqual(response.status_code, 200)
        self.order.invalidate_recordset()
        return response

    def test_cart_offers_the_gift_checkbox(self):
        response = self.url_open('/shop/cart', timeout=90)
        self.assertIn('name="t4_is_gift"', response.text)

    def test_checkbox_marks_and_unmarks_the_order(self):
        response = self._submit_gift(True)
        self.assertTrue(self.order.t4_is_gift)
        self.assertIn('checked="checked"', response.text.split('name="t4_is_gift"')[1][:200])
        self._submit_gift(False)
        self.assertFalse(self.order.t4_is_gift)
