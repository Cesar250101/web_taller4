import json
from types import SimpleNamespace
from unittest.mock import patch

from lxml import html as lxml_html

from odoo.addons.http_routing.models.ir_http import slug
from odoo.tests import tagged
from odoo.addons.web_taller4.controllers.main import WebsiteSaleMarca

from .common import T4HttpCase, T4TransactionCase

CARD_XPATH = '//*[contains(concat(" ", @class, " "), " t4-product-card ")]'


@tagged('post_install', '-at_install')
class TestHttpShop(T4HttpCase):
    """US2 / FR-015–FR-019 / contracts/routes.md (shop extensions): the
    Taller4 listing, its filters, sort options, pager and OFERTAS."""

    def setUp(self):
        super().setUp()
        self.website_other.domain = False
        self.website_taller4.domain = self.base_url()
        # The website pricelist shows the discount (quickstart prerequisite).
        pricelist_id = self.pricelist_discount.id
        patcher = patch.object(
            type(self.env['website']), 'get_current_pricelist',
            lambda website: website.env['product.pricelist'].browse(pricelist_id))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.categ_url = '/shop/category/%s' % slug(self.categ_sweaters)
        self.brand_a, self.brand_b = self.brands

    def _page(self, url):
        # HTTP requests use their own environment; persist pending fixture
        # writes before the request reads sortable or computed values.
        self.env.flush_all()
        response = self.url_open(url)
        self.assertEqual(response.status_code, 200, url)
        return response.text, lxml_html.fromstring(response.text)

    def _card_names(self, tree):
        return [' '.join(card.xpath('.//*[contains(@class, "t4-product-name")]')[0].text_content().split())
                for card in tree.xpath(CARD_XPATH)]

    def _text(self, tree):
        return ' '.join(tree.text_content().split())

    # -- Page size and pager -------------------------------------------------

    def test_listing_shows_12_products_and_a_numbered_pager(self):
        self.assertEqual(self.website_taller4.shop_ppg, 12)
        _html, tree = self._page(self.categ_url)
        self.assertEqual(len(tree.xpath(CARD_XPATH)), 12)
        self.assertIn('Mostrando 1–12 de 15 productos', self._text(tree))
        pager = tree.xpath('//*[contains(@class, "t4-pager")]')
        self.assertTrue(pager)
        self.assertTrue(pager[0].xpath('.//a[contains(@href, "/page/2")]'))
        self.assertFalse(tree.xpath('//*[contains(@class, "o_wsale_load_more")]'))

        _html, tree = self._page(self.categ_url + '/page/2')
        self.assertEqual(len(tree.xpath(CARD_XPATH)), 3)
        self.assertIn('Mostrando 13–15 de 15 productos', self._text(tree))

    def test_pager_keeps_filters(self):
        _html, tree = self._page('%s?marca_ids=%s,%s&order=name+desc' % (
            self.categ_url, self.brand_a.id, self.brand_b.id))
        links = tree.xpath('//*[contains(@class, "t4-pager")]//a[contains(@href, "/page/2")]/@href')
        self.assertTrue(links)
        self.assertIn('marca_ids=', links[0])
        self.assertIn('order=name', links[0])

    # -- Brand filter --------------------------------------------------------

    def test_marca_ids_filters_by_several_brands(self):
        _html, tree = self._page('%s?marca_ids=%s,%s' % (self.categ_url, self.brand_a.id, self.brand_b.id))
        self.assertIn('de 15 productos', self._text(tree))

        _html, tree = self._page('%s?marca_ids=%s&marca_ids=%s' % (self.categ_url, self.brand_a.id, self.brand_b.id))
        self.assertIn('de 15 productos', self._text(tree))

        _html, tree = self._page('%s?marca_ids=%s' % (self.categ_url, self.brand_a.id))
        names = self._card_names(tree)
        expected = self.products.filtered(lambda p: p.marca_id == self.brand_a).mapped('name')
        self.assertEqual(len(names), 8)
        self.assertEqual(set(names), set(expected))

    def test_marca_id_alias_still_works(self):
        _html, tree = self._page('%s?marca_id=%s' % (self.categ_url, self.brand_b.id))
        names = self._card_names(tree)
        expected = self.products.filtered(lambda p: p.marca_id == self.brand_b).mapped('name')
        self.assertEqual(set(names), set(expected))
        self.assertEqual(len(names), 7)

    # -- Sorting -------------------------------------------------------------

    def test_best_selling_and_name_desc_orders_are_accepted(self):
        self.products[3].t4_sales_qty = 50
        self.products[9].t4_sales_qty = 30
        _html, tree = self._page(self.categ_url + '?order=t4_sales_qty+desc')
        self.assertEqual(self._card_names(tree)[:2], [self.products[3].name, self.products[9].name])

        _html, tree = self._page(self.categ_url + '?order=name+desc')
        names = self._card_names(tree)
        self.assertEqual(names[0], 'T4 Test Product 15')
        self.assertEqual(names, sorted(names, reverse=True))

    def test_unknown_order_falls_back_to_default(self):
        _html, tree = self._page(self.categ_url + '?order=marca_imagen+desc')
        self.assertEqual(len(tree.xpath(CARD_XPATH)), 12)

    def test_sort_selector_lists_the_mockup_options(self):
        _html, tree = self._page(self.categ_url)
        labels = [' '.join(o.text_content().split()) for o in tree.xpath('//select[contains(@class, "t4-sort-select")]/option')]
        for label in ('Más vendido', 'Más nuevo', 'Nombre A–Z', 'Nombre Z–A',
                      'Precio: menor a mayor', 'Precio: mayor a menor'):
            self.assertIn(label, labels)

    # -- OFERTAS -------------------------------------------------------------

    def test_ofertas_lists_only_discounted_products_with_badge(self):
        _html, tree = self._page('/shop?ofertas=1')
        cards = tree.xpath(CARD_XPATH)
        self.assertEqual(self._card_names(tree), [self.products[0].name])
        card = cards[0]
        self.assertIn('-20%', card.text_content())
        self.assertTrue(card.xpath('.//*[contains(@class, "t4-price-sale")]'))
        self.assertTrue(card.xpath('.//del'))

    def test_regular_card_has_no_sale_badge(self):
        _html, tree = self._page('%s?order=name+desc' % self.categ_url)
        card = [c for c in tree.xpath(CARD_XPATH) if self.products[14].name in c.text_content()][0]
        self.assertNotIn('%', card.text_content())
        self.assertFalse(card.xpath('.//del'))

    # -- Filters, breadcrumb, quick add ---------------------------------------

    def test_category_page_has_breadcrumb_tabs_and_filters(self):
        _html, tree = self._page('/shop/category/%s' % slug(self.categ_mujer))
        text = self._text(tree)
        crumbs = [' '.join(li.text_content().split()) for li in tree.xpath('//*[contains(@class, "t4-breadcrumb")]//li')]
        self.assertEqual(crumbs[:3], ['Inicio', 'Categorías', 'Mujer'])
        self.assertTrue(tree.xpath('//*[contains(@class, "t4-shop-chips")]//a[contains(@href, "/shop/category/%s")]' % slug(self.categ_sweaters)))
        self.assertIn('Ver todo', text)
        self.assertIn('Filtrar por', text)
        self.assertIn('Limpiar filtros', text)
        for label in ('Modelo', 'Talla', 'Marca', 'Color', 'Precio', 'Material'):
            self.assertTrue(tree.xpath('//*[contains(@class, "t4-filter-title")][normalize-space()="%s"]' % label), label)
        brands = [' '.join(e.text_content().split()) for e in tree.xpath('//*[contains(@class, "t4-filter-brand")]')]
        self.assertIn('T4 Test Brand A', brands)
        for label in ('Hasta $15.000', '$15.000 – $30.000', '$30.000 – $50.000', 'Más de $50.000'):
            self.assertIn(label, text)
        self.assertTrue(tree.xpath('//*[contains(@class, "t4-swatch")]'))

    def test_subcateg_filter_narrows_to_the_model(self):
        tops = self.env['product.public.category'].create({'name': 'Tops', 'parent_id': self.categ_mujer.id})
        top_product = self.products[5].copy({'name': 'T4 Test Top', 'is_published': True,
                                             'public_categ_ids': [(6, 0, [tops.id])]})
        _html, tree = self._page('/shop/category/%s?subcateg=%s' % (slug(self.categ_mujer), tops.id))
        self.assertEqual(self._card_names(tree), [top_product.name])

    def test_price_range_filter(self):
        # list prices 10.000 .. 24.000: 6 products up to 15.000.
        _html, tree = self._page(self.categ_url + '?max_price=15000')
        self.assertIn('de 6 productos', self._text(tree))

    def test_brand_attributes_and_price_filters_combine(self):
        attribute_params = '&'.join('attrib=%s-%s' % (attr.id, attr.value_ids[0].id)
                                    for attr in (self.attr_color, self.attr_size, self.attr_material))
        _html, tree = self._page('%s?marca_ids=%s&max_price=15000&%s' % (
            self.categ_url, self.brand_a.id, attribute_params))
        self.assertEqual(set(self._card_names(tree)), set(self.products[:6:2].mapped('name')))
        self.assertEqual(len(tree.xpath('//input[@name="attrib"][@checked]')), 3)

    def test_quick_add_uses_native_cart_form_and_configurator(self):
        single = self.env['product.template'].create({
            # Keep this product on page 1 when sorting the 16-item fixture.
            'name': 'T4 Test Product 00 Single', 'type': 'consu', 'sale_ok': True, 'is_published': True,
            'list_price': 5000, 'public_categ_ids': [(6, 0, [self.categ_sweaters.id])],
        })
        _html, tree = self._page(self.categ_url + '?order=name+asc')
        cards = {' '.join(c.xpath('.//*[contains(@class, "t4-product-name")]')[0].text_content().split()): c
                 for c in tree.xpath(CARD_XPATH)}
        self.assertTrue(tree.xpath('//*[@id="wrap"][contains(@class, "oe_website_sale")]'))
        self.assertTrue(tree.xpath('//*[@id="products_grid"][contains(@class, "t4-product-grid")]'))
        self.assertTrue(cards[single.name].xpath('.//button[contains(@class, "t4-quick-add")][contains(@class, "a-submit")]'))
        self.assertEqual(cards[single.name].tag, 'form')
        self.assertEqual(cards[single.name].get('action'), '/shop/cart/update')
        variant_card = cards[self.products[0].name]
        self.assertTrue(variant_card.xpath('.//button[contains(@class, "t4-quick-add")][contains(@class, "a-submit")]'))
        self.assertEqual(variant_card.get('data-t4-configure'), '1')
        self.assertTrue(variant_card.xpath('.//input[@name="product_id"][@value!="False"]'))
        self.assertFalse(variant_card.xpath('.//a[contains(@class, "t4-quick-add")]'))

    def test_native_configurator_exposes_variant_and_no_variant_choices(self):
        product = self.products[0]
        payload = {'jsonrpc': '2.0', 'method': 'call', 'id': 1, 'params': {
            'product_id': product.product_variant_ids[0].id,
            'variant_values': [], 'pricelist_id': self.pricelist_discount.id,
            'force_dialog': True, 'add_qty': 1,
        }}
        self.env.flush_all()
        response = self.url_open('/sale_product_configurator/show_advanced_configurator_website',
                                 data=json.dumps(payload), headers={'Content-Type': 'application/json'})
        result = response.json()
        self.assertNotIn('error', result, result.get('error'))
        tree = lxml_html.fromstring(result['result'])
        text = self._text(tree)
        for attribute in (self.attr_color, self.attr_size, self.attr_material):
            self.assertIn(attribute.name, text)
        self.assertTrue(tree.xpath('//*[@data-attribute_exclusions]'))

    def test_empty_search_suggests_top_categories(self):
        _html, tree = self._page('/shop?search=zzqxyw')
        self.assertTrue(tree.xpath('//*[contains(@class, "t4-shop-empty")]'))
        self.assertTrue(tree.xpath('//*[contains(@class, "t4-shop-empty")]//a[contains(@href, "/shop/category/%s")]' % slug(self.categ_mujer)))

    def test_search_page_finds_misspelled_words(self):
        self.products[2].name = 'Chaqueta de lana'
        _html, tree = self._page('/shop?search=chaketa')
        self.assertIn('Chaqueta de lana', self._card_names(tree))

    # -- Autocomplete (public) -----------------------------------------------

    def test_autocomplete_suggests_brands_to_public(self):
        payload = {'jsonrpc': '2.0', 'method': 'call', 'id': 1, 'params': {
            'search_type': 'products', 'term': 'T4 Test Brand', 'order': 'name asc',
            'limit': 5, 'max_nb_chars': 999,
            'options': {'displayImage': True, 'displayDescription': False, 'displayDetail': False,
                        'displayExtraLink': False, 'allowFuzzy': True},
        }}
        response = self.url_open('/website/snippet/autocomplete', data=json.dumps(payload),
                                 headers={'Content-Type': 'application/json'})
        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertNotIn('error', result, result.get('error'))
        urls = [r['website_url'] for r in result['result']['results']]
        self.assertIn('/shop?marca_ids=%s' % self.brand_a.id, urls)
        brand_row = [r for r in result['result']['results'] if r['website_url'] == '/shop?marca_ids=%s' % self.brand_a.id][0]
        self.assertIn('/t4/marca/%s/logo' % self.brand_a.id, brand_row['image_url'])

    # -- Other website --------------------------------------------------------

    def test_other_website_keeps_native_listing(self):
        self.website_taller4.domain = False
        self.website_other.domain = self.base_url()
        _html, tree = self._page(self.categ_url)
        self.assertFalse(tree.xpath(CARD_XPATH))
        self.assertEqual(len(tree.xpath('//td[contains(@class, "oe_product")]')), 15)
        # Taller4-only parameters are ignored there.
        _html, tree = self._page(self.categ_url + '?ofertas=1')
        self.assertEqual(len(tree.xpath('//td[contains(@class, "oe_product")]')), 15)


@tagged('post_install', '-at_install')
class TestShopUpgrade(T4TransactionCase):
    """16.0.2.0.2 post-migration steps (T054)."""

    def test_selected_brand_does_not_change_rotated_order(self):
        website = self.website_taller4
        brands = self.brands
        with patch('odoo.addons.web_taller4.controllers.main.request',
                   SimpleNamespace(website=website, env=self.env)), \
                patch.object(type(website), '_t4_brands_rotated',
                             lambda website, **kwargs: brands):
            rows = WebsiteSaleMarca()._t4_filter_brands(self.categ_mujer, [brands[1].id])
        self.assertEqual([row[0] for row in rows], brands.ids)

    def test_upgrade_sets_page_size_and_is_idempotent(self):
        self.website_taller4.shop_ppg = 20
        other_ppg = self.website_other.shop_ppg
        Template = self.env['product.template']
        result = Template._t4_upgrade_listing()
        self.assertTrue(result['ppg_set'])
        self.assertEqual(self.website_taller4.shop_ppg, 12)
        self.assertEqual(self.website_other.shop_ppg, other_ppg)
        self.assertFalse(Template._t4_upgrade_listing()['ppg_set'])

    def test_upgrade_fills_missing_search_text(self):
        product = self.products[0]
        self.env.cr.execute('UPDATE product_template SET t4_search_text = NULL WHERE id = %s', [product.id])
        product.invalidate_recordset(['t4_search_text'])
        result = self.env['product.template']._t4_upgrade_listing()
        self.assertGreaterEqual(result['search_text_filled'], 1)
        self.assertIn('t4 test product 01', product.t4_search_text)

    def test_upgrade_initializes_legacy_null_sales_quantities(self):
        product = self.products[0]
        self.env.flush_all()
        self.env.cr.execute('UPDATE product_template SET t4_sales_qty = NULL WHERE id = %s', [product.id])
        product.invalidate_recordset(['t4_sales_qty'])
        result = self.env['product.template']._t4_upgrade_listing()
        self.assertGreaterEqual(result['sales_qty_initialized'], 1)
        product.flush_recordset(['t4_sales_qty'])
        self.env.cr.execute('SELECT t4_sales_qty FROM product_template WHERE id = %s', [product.id])
        self.assertEqual(self.env.cr.fetchone()[0], 0)
