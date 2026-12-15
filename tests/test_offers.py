from datetime import timedelta

from odoo import fields
from odoo.tests import tagged

from .common import T4_SEARCH_ORDER, T4TransactionCase, t4_search_options


@tagged('post_install', '-at_install')
class TestOffers(T4TransactionCase):
    """FR-019 / research.md R5: a product is "on sale" when the website
    pricelist gives it a lower price than its regular price; OFERTAS lists
    exactly those products."""

    def setUp(self):
        super().setUp()
        self.website = self.website_taller4.with_context(website_id=self.website_taller4.id)
        self.pricelist = self.pricelist_discount
        self.discounted = self.products[0]
        self.regular = self.products[1]
        self.Template = self.env['product.template']

    def test_discounted_product_is_on_sale_with_rounded_percentage(self):
        info = self.discounted._t4_sale_info(self.website, self.pricelist)
        self.assertTrue(info['on_sale'])
        self.assertEqual(info['percent'], 20)
        self.assertGreater(info['list_price'], info['price'])

    def test_undiscounted_product_is_not_on_sale(self):
        info = self.regular._t4_sale_info(self.website, self.pricelist)
        self.assertFalse(info['on_sale'])
        self.assertEqual(info['percent'], 0)
        self.assertEqual(info['list_price'], info['price'])

    def test_percentage_is_rounded_half_up(self):
        percent = self.Template._t4_discount_percent
        self.assertEqual(percent(10000, 8000), 20)
        self.assertEqual(percent(9990, 6990), 30)
        self.assertEqual(percent(1000, 875), 13)
        self.assertEqual(percent(0, 0), 0)
        self.assertEqual(percent(1000, 1200), 0)

    def test_offer_products_are_exactly_the_discounted_ones(self):
        offers = self.Template._t4_offer_products(self.website, self.pricelist, self.products)
        self.assertEqual(offers, self.discounted)

    def test_offer_prefilter_keeps_the_discounted_product(self):
        domain = self.Template._t4_offer_prefilter_domain(self.pricelist)
        candidates = self.Template.search(domain + [('id', 'in', self.products.ids)])
        self.assertEqual(candidates, self.discounted)

    def test_expired_pricelist_item_drops_the_product(self):
        self.pricelist.item_ids.date_end = fields.Datetime.now() - timedelta(days=1)
        self.assertFalse(self.discounted._t4_sale_info(self.website, self.pricelist)['on_sale'])
        self.assertFalse(self.Template._t4_offer_products(self.website, self.pricelist, self.products))
        domain = self.Template._t4_offer_prefilter_domain(self.pricelist)
        self.assertFalse(self.Template.search(domain + [('id', 'in', self.products.ids)]))

    def test_shop_search_with_ofertas_option_returns_candidates_only(self):
        options = t4_search_options(t4_ofertas=True, t4_pricelist_id=self.pricelist.id)
        _count, details, _fuzzy = self.website._search_with_fuzzy(
            'products_only', '', limit=None, order=T4_SEARCH_ORDER, options=options)
        results = details[0]['results']
        self.assertIn(self.discounted, results)
        self.assertFalse((results & self.products) - self.discounted)
