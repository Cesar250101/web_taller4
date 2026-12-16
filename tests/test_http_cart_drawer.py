import json
from unittest.mock import patch

from lxml import html

from odoo.tests import tagged

from .common import T4HttpCase


@tagged('post_install', '-at_install')
class TestHttpCartDrawer(T4HttpCase):
    """US4: session cart, native mutations and website isolation."""

    def setUp(self):
        super().setUp()
        self.website_other.domain = False
        self.website_taller4.domain = self.base_url()
        pricelist_id = self.pricelist_discount.id
        patcher = patch.object(
            type(self.env['website']), 'get_current_pricelist',
            lambda website: website.env['product.pricelist'].browse(pricelist_id))
        patcher.start()
        self.addCleanup(patcher.stop)

    def _json(self, route, **params):
        self.env.flush_all()
        response = self.url_open(route, data=json.dumps({
            'jsonrpc': '2.0', 'method': 'call', 'id': 1, 'params': params,
        }), headers={'Content-Type': 'application/json'}, timeout=90)
        return response.json()

    def _drawer(self):
        result = self._json('/t4/cart/drawer')
        self.assertNotIn('error', result)
        return result['result']

    def test_empty_cart(self):
        result = self._drawer()
        self.assertEqual(result['cart_quantity'], 0)
        self.assertIn('Tu carro está vacío', result['html'])
        self.assertIn('SEGUIR COMPRANDO', result['html'])

    def test_lines_discount_accessories_and_native_updates(self):
        product = self.products[0].product_variant_ids[0]
        accessory = self.products[2].product_variant_ids[0]
        self.products[0].accessory_product_ids = accessory
        result = self._json('/shop/cart/update_json', product_id=product.id,
                            add_qty=2, display=False)['result']
        line_id = result['line_id']
        drawer = self._drawer()
        self.assertEqual(drawer['cart_quantity'], 2)
        tree = html.fromstring(drawer['html'])
        line = tree.xpath('//*[@data-line-id="%s"]' % line_id)[0]
        self.assertIn(self.products[0].name, line.text_content())
        self.assertIn(self.brands[0].name, line.text_content())
        self.assertTrue(line.xpath('.//del'))
        self.assertTrue(line.xpath('.//*[contains(@class, "t4-price-sale")]'))
        self.assertIn(accessory.name, tree.text_content())
        self.assertTrue(tree.xpath('//a[@href="/shop/checkout"]'))
        self._json('/shop/cart/update_json', product_id=product.id,
                   line_id=line_id, set_qty=3, display=False)
        self.assertEqual(self._drawer()['cart_quantity'], 3)
        self._json('/shop/cart/update_json', product_id=product.id,
                   line_id=line_id, set_qty=0, display=False)
        self.assertEqual(self._drawer()['cart_quantity'], 0)

    def test_other_website_is_refused(self):
        self.website_taller4.domain = False
        self.website_other.domain = self.base_url()
        result = self._json('/t4/cart/drawer')
        self.assertEqual(result.get('error', {}).get('code'), 404)
