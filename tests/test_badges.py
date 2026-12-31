"""Product badges of the mockup: "-XX%", "NUEVO" and "AGOTADO"."""
from unittest.mock import patch

from lxml import html as lxml_html

from odoo.tests.common import tagged

from .common import T4HttpCase

CARD_XPATH = '//*[contains(@class, "t4-product-grid")]//*[contains(@class, "t4-product-card")]'


@tagged('post_install', '-at_install', 't4_badges')
class TestBadges(T4HttpCase):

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
        self.product = self.products[0]

    def _ribbon(self, tipo):
        return self.env['product.ribbon'].create({'html': tipo, 'tipo': tipo})

    def _card(self, product):
        self.env.flush_all()
        response = self.url_open('/shop?ofertas=1')
        self.assertEqual(response.status_code, 200)
        cards = lxml_html.fromstring(response.text).xpath(CARD_XPATH)
        return [c for c in cards if product.name in c.text_content()][0]

    def _badges(self, node):
        return [' '.join(b.text_content().split())
                for b in node.xpath('.//*[contains(concat(" ", @class, " "), " t4-badge ")]')]

    def test_product_in_stock_is_not_sold_out(self):
        self.assertFalse(self.product._t4_is_sold_out(self.website_taller4))

    def test_sold_out_ribbon_types_mark_the_product(self):
        for tipo in ('agotado', 'fuera_stock'):
            self.product.website_ribbon_id = self._ribbon(tipo)
            self.assertTrue(self.product._t4_is_sold_out(self.website_taller4), tipo)

    def test_tracked_product_without_stock_is_sold_out_only_if_it_cannot_be_ordered(self):
        if 'allow_out_of_stock_order' not in self.env['product.template']._fields:
            self.skipTest('website_sale_stock is not installed')
        product = self.env['product.template'].create({'name': 'T4 Tracked', 'type': 'product'})
        product.allow_out_of_stock_order = False
        self.assertTrue(product._t4_is_sold_out(self.website_taller4))
        product.allow_out_of_stock_order = True
        self.assertFalse(product._t4_is_sold_out(self.website_taller4))

    def test_discounted_card_shows_the_percentage(self):
        card = self._card(self.product)
        self.assertEqual(self._badges(card), ['-20%'])
        self.assertTrue(card.xpath('.//button[contains(@class, "t4-quick-add")]'))

    def test_sold_out_card_replaces_badges_and_hides_quick_add(self):
        self.product.website_ribbon_id = self._ribbon('agotado')
        card = self._card(self.product)
        self.assertEqual(self._badges(card), ['AGOTADO'])
        self.assertFalse(card.xpath('.//button[contains(@class, "t4-quick-add")]'))
