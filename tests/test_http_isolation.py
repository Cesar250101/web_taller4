from lxml import html as lxml_html

from odoo.tests import tagged

from .common import T4HttpCase


@tagged('post_install', '-at_install')
class TestHttpIsolation(T4HttpCase):
    """SC-006 / FR-034: the "Other" website renders no Taller4 markup and
    nothing introduced by the dependencies that are new on the database."""

    def setUp(self):
        super().setUp()
        # Route the test HTTP host to the "Other" website.
        self.website_taller4.domain = False
        self.env.flush_all()
        self.website_other.domain = self.base_url()

    def _get_other_pages(self):
        return {
            'home': '/',
            'shop': '/shop',
            'product': self.products[0].website_url,
            'cart': '/shop/cart',
        }

    def _fetch(self, url):
        self.env.flush_all()
        response = self.url_open(url, timeout=90)
        self.assertEqual(response.status_code, 200, 'GET %s' % url)
        return response.text

    def _t4_class_tokens(self, page):
        tree = lxml_html.fromstring(page)
        tokens = set()
        for element in tree.xpath('//*[@class]'):
            for token in element.get('class').split():
                if token.startswith('t4-') or token.startswith('s_t4_'):
                    tokens.add(token)
        return tokens

    def test_other_website_renders_no_taller4_markup(self):
        for name, url in self._get_other_pages().items():
            with self.subTest(page=name):
                page = self._fetch(url)
                self.assertFalse(self._t4_class_tokens(page),
                                 'Taller4 classes leaked on %s' % url)
                self.assertNotIn('s_t4_', page, 'Taller4 snippet markup leaked on %s' % url)

    def test_taller4_shop_shows_brand_to_public(self):
        # Guard counterpart: Taller4 still renders its markup, and the brand
        # on the card does not need ACLs on method_minori.marcas.
        self.website_other.domain = False
        self.website_taller4.domain = self.base_url()
        page = self._fetch('/shop')
        self.assertIn('t4-shop-wrapper', self._t4_class_tokens(page))
        # Brand names are read with sudo for the brand filter (US2).
        self.assertIn('t4-filter-brand', self._t4_class_tokens(page))
        self.assertIn('T4 Test Brand A', page)

    def test_other_website_renders_no_wishlist(self):
        for name, url in self._get_other_pages().items():
            with self.subTest(page=name):
                page = self._fetch(url)
                self.assertNotIn('o_add_wishlist', page, 'Wishlist button on %s' % url)
                self.assertNotIn('o_wsale_my_wish', page, 'Wishlist header link on %s' % url)
