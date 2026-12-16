import json

from lxml import html as lxml_html

from odoo.tests import tagged

from .common import T4HttpCase


@tagged('post_install', '-at_install')
class TestSnippetRoutes(T4HttpCase):
    """T041b, contracts/routes.md: "Lo nuevo" and "Nuestras marcas" load
    their content at view time, so a Home saved in the website editor keeps
    only an empty shell and never freezes products or brands."""

    def setUp(self):
        super().setUp()
        self.website_other.domain = False
        self.website_taller4.domain = self.base_url()
        self.ribbon_new = self.env['product.ribbon'].create({
            'html': 'Nuevo', 'tipo': 'nuevo',
            'bg_color': '#FFFFFF', 'text_color': '#000000',
        })

    def _json(self, route, **params):
        payload = {'jsonrpc': '2.0', 'method': 'call', 'id': 1, 'params': params}
        response = self.url_open(route, data=json.dumps(payload),
                                 headers={'Content-Type': 'application/json'})
        self.assertEqual(response.status_code, 200, route)
        return response.json()

    def _fragment(self, route, **params):
        result = self._json(route, **params)
        self.assertNotIn('error', result, result.get('error'))
        html = result['result']['html']
        return html, lxml_html.fromstring('<div>%s</div>' % html)

    def _home_section(self, name):
        response = self.url_open('/taller4')
        self.assertEqual(response.status_code, 200)
        tree = lxml_html.fromstring(response.text)
        sections = tree.xpath('//*[@id="wrap"]//*[@data-snippet="%s"]' % name)
        self.assertTrue(sections, name)
        return sections[0]

    # -- Lo nuevo ------------------------------------------------------------

    def test_new_arrivals_route_lists_new_products_with_real_price(self):
        new_products = self.products[:5]
        new_products.write({'website_ribbon_id': self.ribbon_new.id})
        _html, tree = self._fragment('/t4/snippet/new_arrivals', limit=4)
        cards = tree.xpath('.//*[contains(@class, "t4-product-card")]')
        self.assertEqual(len(cards), 4)
        names = {' '.join(c.xpath('.//*[contains(@class, "t4-product-name")]')[0].text_content().split())
                 for c in cards}
        self.assertTrue(names <= set(new_products.mapped('name')))
        for card in cards:
            self.assertIn('NUEVO', card.text_content().upper())
            price = card.xpath('.//*[contains(@class, "t4-product-price")]')[0].text_content()
            self.assertRegex(price, r'\d')
            self.assertNotIn('XX', price)
        # Single-variant products would get a quick-add button; these have variants.
        self.assertTrue(tree.xpath('.//*[contains(@class, "t4-quick-add")]'))

    def test_new_arrivals_route_ignores_products_not_marked_new(self):
        html, tree = self._fragment('/t4/snippet/new_arrivals')
        self.assertNotIn('T4 Test Product', html)
        for card in tree.xpath('.//*[contains(@class, "t4-product-card")]'):
            self.assertIn('NUEVO', card.text_content().upper())

    def test_new_arrivals_route_returns_current_data(self):
        """A product marked new after the Home was rendered (or saved in the
        editor) shows up on the next view."""
        self._home_section('s_t4_new_arrivals')
        self.products[7].website_ribbon_id = self.ribbon_new
        html, _tree = self._fragment('/t4/snippet/new_arrivals')
        self.assertIn(self.products[7].name, html)

    def test_new_arrivals_route_clamps_limit(self):
        self.products.write({'website_ribbon_id': self.ribbon_new.id})
        _html, tree = self._fragment('/t4/snippet/new_arrivals', limit=999)
        self.assertEqual(len(tree.xpath('.//*[contains(@class, "t4-product-card")]')), 12)
        _html, tree = self._fragment('/t4/snippet/new_arrivals', limit='x')
        self.assertEqual(len(tree.xpath('.//*[contains(@class, "t4-product-card")]')), 4)

    # -- Nuestras marcas -----------------------------------------------------

    def test_brands_route_shows_only_uploaded_logos(self):
        brand_a, brand_b = self.brands
        brand_b.marca_imagen = False
        _html, tree = self._fragment('/t4/snippet/brands')
        self.assertTrue(tree.xpath('.//*[contains(@class, "t4-marquee")]//*[contains(@class, "t4-marquee-track")]'))
        self.assertTrue(tree.xpath('.//img[@src="/t4/marca/%s/logo"]' % brand_a.id))
        text_tiles = [' '.join(t.text_content().split()) for t in tree.xpath(
            './/*[contains(@class, "t4-brand-tile-text")]')]
        self.assertNotIn(brand_b.name, text_tiles)
        self.assertFalse(tree.xpath('.//a[@title=$name]', name=brand_b.name))

    def test_brands_route_skips_inactive_brands(self):
        self.brands[1].active = False
        html, _tree = self._fragment('/t4/snippet/brands')
        self.assertIn(self.brands[0].name, html)
        self.assertNotIn(self.brands[1].name, html)

    # -- Taller4 only --------------------------------------------------------

    def test_routes_refuse_other_website(self):
        self.website_taller4.domain = False
        self.website_other.domain = self.base_url()
        self.products[:2].write({'website_ribbon_id': self.ribbon_new.id})
        for route in ('/t4/snippet/new_arrivals', '/t4/snippet/brands'):
            with self.subTest(route=route):
                result = self._json(route)
                self.assertNotIn('result', result)
                self.assertEqual(result['error']['code'], 404)

    # -- Saved arch keeps an empty shell -------------------------------------

    def test_home_shells_are_empty(self):
        """What the editor saves: the section heading and an empty container,
        never rendered product cards or brand tiles."""
        self.products[:5].write({'website_ribbon_id': self.ribbon_new.id})
        for name, route, rendered in (
            ('s_t4_new_arrivals', '/t4/snippet/new_arrivals', 't4-product-card'),
            ('s_t4_brands', '/t4/snippet/brands', 't4-brand-tile'),
        ):
            with self.subTest(section=name):
                section = self._home_section(name)
                body = section.xpath('.//*[@data-t4-snippet-route]')
                self.assertEqual(len(body), 1)
                self.assertEqual(body[0].get('data-t4-snippet-route'), route)
                self.assertFalse(len(body[0]))
                self.assertFalse((body[0].text or '').strip())
                self.assertFalse(section.xpath('.//*[contains(@class, "%s")]' % rendered))

    def test_snippet_templates_have_no_dynamic_qweb(self):
        """The registered snippets are static, so the arch the editor stores
        never depends on render-time data."""
        for name in ('s_t4_new_arrivals', 's_t4_brands'):
            with self.subTest(snippet=name):
                arch = self.env.ref('web_taller4.%s' % name).arch_db
                for directive in ('t-foreach', 't-set', 't-esc', 't-out'):
                    self.assertNotIn(directive, arch)
