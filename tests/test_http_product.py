import json
from unittest.mock import patch

from lxml import html as lxml_html

from odoo.addons.http_routing.models.ir_http import slug
from odoo.tests import new_test_user, tagged

from .common import T4HttpCase

PAGE_XPATH = '//*[contains(concat(" ", @class, " "), " t4-product-page ")]'


@tagged('post_install', '-at_install')
class TestHttpProduct(T4HttpCase):
    """US3 / FR-021, FR-022, FR-022a: the Taller4 product page, its
    breadcrumb, sale price, native variant hooks, accordions, related
    products and favorites.

    The product page is rendered inside ``t-cache="pricelist,product"``:
    the fixture data shown on it is set once in ``setUpClass`` and never
    changed by a test, so a cached rendering is always the right one."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.product_main = cls.products[1]
        cls.product_main.write({
            't4_materials_care': '<p>100% lana merino. Lavar a mano en agua fría.</p>',
            'alternative_product_ids': [(6, 0, cls.products[2].ids)],
        })
        cls.product_plain = cls.env['product.template'].create({
            'name': 'T4 Test Plain Product',
            'type': 'consu',
            'sale_ok': True,
            'list_price': 7000,
            'is_published': True,
            'website_id': False,
        })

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

    def _page(self, url):
        self.env.flush_all()
        response = self.url_open(url)
        self.assertEqual(response.status_code, 200, url)
        return lxml_html.fromstring(response.text)

    def _text(self, element):
        return ' '.join(element.text_content().split())

    def _json(self, route, **params):
        self.env.flush_all()
        payload = {'jsonrpc': '2.0', 'method': 'call', 'id': 1, 'params': params}
        response = self.url_open(route, data=json.dumps(payload),
                                 headers={'Content-Type': 'application/json'})
        self.assertEqual(response.status_code, 200, route)
        result = response.json()
        self.assertNotIn('error', result, result.get('error'))
        return result['result']

    def _wished_ids(self):
        self.env.flush_all()
        return json.loads(self.url_open('/shop/wishlist?count=1').text)

    def _crumbs(self, tree):
        return tree.xpath('//*[contains(@class, "t4-product-breadcrumb")]//li')

    # -- Breadcrumb (FR-021) ---------------------------------------------------

    def test_breadcrumb_links_every_category_level(self):
        tree = self._page(self.product_main.website_url)
        crumbs = self._crumbs(tree)
        self.assertEqual([self._text(li) for li in crumbs],
                         ['Inicio', 'Mujer', 'Sweaters y polerones', self.product_main.name])
        hrefs = [li.xpath('.//a/@href') for li in crumbs]
        self.assertEqual(hrefs[0], ['/'])
        self.assertEqual(hrefs[1], ['/shop/category/%s' % slug(self.categ_mujer)])
        self.assertEqual(hrefs[2], ['/shop/category/%s' % slug(self.categ_sweaters)])
        self.assertEqual(hrefs[3], [], 'The current product is not a link')

    def test_breadcrumb_without_category_falls_back_to_shop(self):
        tree = self._page(self.product_plain.website_url)
        crumbs = self._crumbs(tree)
        self.assertEqual([self._text(li) for li in crumbs],
                         ['Inicio', 'Tienda', self.product_plain.name])
        self.assertEqual(crumbs[1].xpath('.//a/@href'), ['/shop'])

    # -- Price (FR-019, FR-022) -----------------------------------------------

    def test_discounted_product_shows_badge_and_struck_price(self):
        tree = self._page(self.products[0].website_url)
        price = tree.xpath('//*[contains(@class, "t4-pdp-price")]')
        self.assertTrue(price)
        badge = price[0].xpath('.//*[contains(@class, "t4-badge-sale")]')
        self.assertTrue(badge)
        self.assertEqual(self._text(badge[0]), '-20%')
        current = price[0].xpath('.//*[contains(@class, "oe_price")]')
        self.assertTrue(current)
        self.assertIn('t4-price-sale', current[0].get('class'))
        self.assertIn('8.000', self._text(current[0]))
        regular = price[0].xpath('.//*[contains(@class, "oe_default_price")]')
        self.assertTrue(regular)
        self.assertNotIn('d-none', regular[0].get('class'))
        self.assertIn('10.000', self._text(regular[0]))

    def test_regular_product_has_no_sale_badge(self):
        tree = self._page(self.product_main.website_url)
        price = tree.xpath('//*[contains(@class, "t4-pdp-price")]')[0]
        badge = price.xpath('.//*[contains(@class, "t4-badge-sale")]')
        self.assertTrue(not badge or 'd-none' in badge[0].get('class'))
        regular = price.xpath('.//*[contains(@class, "oe_default_price")]')
        self.assertTrue(regular and 'd-none' in regular[0].get('class'))

    # -- Page elements (FR-022) -----------------------------------------------

    def test_product_page_follows_the_mockup(self):
        tree = self._page(self.product_main.website_url)
        page = tree.xpath(PAGE_XPATH)
        self.assertTrue(page, 'Taller4 product page markup')
        text = self._text(page[0])
        brand = tree.xpath('//*[contains(@class, "t4-pdp-brand")]')
        self.assertTrue(brand)
        self.assertEqual(self._text(brand[0]), 'T4 Test Brand B')
        self.assertEqual(self._text(tree.xpath('//h1[contains(@class, "t4-pdp-name")]')[0]),
                         self.product_main.name)
        self.assertIn('Paga con Webpay o Mercado Pago', text)
        self.assertTrue(tree.xpath('//a[@href="/guia-de-tallas"][normalize-space()="Guía de tallas"]'))
        self.assertTrue(tree.xpath('//*[contains(@class, "t4-color-name")]'))
        self.assertTrue(tree.xpath('//*[@id="add_to_cart"][contains(normalize-space(), "AGREGAR AL CARRO")]'))
        self.assertTrue(tree.xpath('//*[contains(@class, "css_quantity")]//input[@name="add_qty"]'))
        heart = tree.xpath('//button[contains(@class, "t4-wish-toggle")]')
        self.assertTrue(heart)
        self.assertEqual(heart[0].get('aria-pressed'), 'false')
        notes = tree.xpath('//*[contains(@class, "t4-pdp-services")]')
        self.assertTrue(notes)
        for label in ('Retiro gratis en tienda', 'Despacho a todo Chile', 'Compra 100% segura'):
            self.assertIn(label, self._text(notes[0]))
        self.assertNotIn('despacho gratis', text.lower())
        # Native thumbnails gallery.
        self.assertTrue(tree.xpath('//*[contains(@class, "o_wsale_product_images")]//*[@id="o-carousel-product"]'))

    def test_accordions_show_description_materials_and_returns(self):
        tree = self._page(self.product_main.website_url)
        titles = [self._text(s) for s in tree.xpath('//details[contains(@class, "t4-accordion")]/summary')]
        self.assertEqual(titles, ['Descripción', 'Materiales y cuidados', 'Cambios y devoluciones'])
        materials = tree.xpath('//details[contains(@class, "t4-accordion")][2]')[0]
        self.assertIn('100% lana merino', self._text(materials))
        returns = tree.xpath('//details[contains(@class, "t4-accordion")][3]')[0]
        self.assertTrue(returns.xpath('.//a[@href="/cambios-y-devoluciones"]'))

    def test_brand_and_empty_materials_are_hidden(self):
        tree = self._page(self.product_plain.website_url)
        self.assertTrue(tree.xpath(PAGE_XPATH))
        self.assertFalse(tree.xpath('//*[contains(@class, "t4-pdp-brand")]'))
        titles = [self._text(s) for s in tree.xpath('//details[contains(@class, "t4-accordion")]/summary')]
        self.assertNotIn('Materiales y cuidados', titles)
        self.assertIn('Cambios y devoluciones', titles)
        # No size attribute, no size guide.
        self.assertFalse(tree.xpath('//a[@href="/guia-de-tallas"]'))

    def test_related_products_come_from_alternatives(self):
        tree = self._page(self.product_main.website_url)
        related = tree.xpath('//*[contains(@class, "t4-pdp-related")]')
        self.assertTrue(related)
        self.assertIn('También te puede gustar', self._text(related[0]))
        names = [self._text(a) for a in related[0].xpath('.//*[contains(@class, "t4-product-name")]')]
        self.assertEqual(names, [self.products[2].name])

    def test_native_variant_hooks_are_kept(self):
        tree = self._page(self.product_main.website_url)
        form = tree.xpath('//form[@action="/shop/cart/update"]')
        self.assertTrue(form)
        main = form[0].xpath('.//*[contains(@class, "js_product")][contains(@class, "js_main_product")]')
        self.assertTrue(main)
        self.assertTrue(main[0].xpath('.//input[@name="product_id"][contains(@class, "product_id")]'))
        self.assertTrue(main[0].xpath('.//input[@name="product_template_id"]'))
        self.assertTrue(main[0].xpath('.//*[@data-attribute_exclusions]'))
        for attribute in (self.attr_color, self.attr_size):
            self.assertTrue(main[0].xpath('.//li[@data-attribute_id="%s"]//input[contains(@class, "js_variant_change")]' % attribute.id))
        self.assertTrue(tree.xpath('//*[@id="product_detail_main"][@data-image_layout]'))
        self.assertTrue(tree.xpath('//*[@id="product_detail"][contains(@class, "oe_website_sale")]'))

    # -- Favorites (FR-022a) --------------------------------------------------

    def test_wishlist_add_route_accepts_the_product(self):
        variant = self.product_main.product_variant_ids[0]
        result = self._json('/shop/wishlist/add', product_id=variant.id)
        self.assertTrue(result)
        self.assertEqual(self._wished_ids(), [variant.id])
        tree = self._page('/shop/wishlist')
        section = tree.xpath('//*[contains(@class, "t4-wishlist")][contains(@class, "wishlist-section")]')
        self.assertTrue(section, 'Taller4 favorites page')
        self.assertIn('Mis favoritos', self._text(section[0]))
        row = section[0].xpath('.//tr[@data-product-id="%s"]' % variant.id)
        self.assertTrue(row)
        self.assertTrue(row[0].xpath('.//button[contains(@class, "o_wish_add")][contains(normalize-space(), "AGREGAR AL CARRO")]'))
        self.assertTrue(row[0].xpath('.//button[contains(@class, "o_wish_rm")]'))

    def test_heart_reflects_and_removes_a_favorite(self):
        variant = self.product_main.product_variant_ids[0]
        self._json('/shop/wishlist/add', product_id=variant.id)
        tree = self._page(self.product_main.website_url)
        heart = tree.xpath('//button[contains(@class, "t4-wish-toggle")]')[0]
        self.assertEqual(heart.get('aria-pressed'), 'true')
        self.assertEqual(json.loads(heart.get('data-t4-wished')), [variant.id])
        self.assertTrue(self._json('/t4/wishlist/remove', product_id=variant.id))
        self.assertEqual(self._wished_ids(), [])

    def test_empty_favorites_page_shows_an_empty_state(self):
        tree = self._page('/shop/wishlist')
        self.assertTrue(tree.xpath('//*[contains(@class, "t4-wishlist-empty")]'))

    def test_signed_in_shopper_reaches_favorites_from_my_account(self):
        new_test_user(self.env, login='t4_portal_fav', password='t4_portal_fav',
                      groups='base.group_portal', website_id=False)
        self.authenticate('t4_portal_fav', 't4_portal_fav')
        variant = self.product_main.product_variant_ids[0]
        self._json('/shop/wishlist/add', product_id=variant.id)
        tree = self._page('/my')
        self.assertTrue(tree.xpath('//*[contains(@class, "o_portal_docs")]//a[@href="/shop/wishlist"][contains(normalize-space(), "Mis favoritos")]'))
        tree = self._page('/shop/wishlist')
        self.assertTrue(tree.xpath('//tr[@data-product-id="%s"]' % variant.id))
        self.assertTrue(self._json('/t4/wishlist/remove', product_id=variant.id))
        self.assertEqual(self._wished_ids(), [])

    def test_signed_in_shopper_can_log_out_from_my_account(self):
        new_test_user(self.env, login='t4_portal_out', password='t4_portal_out',
                      groups='base.group_portal', website_id=False)
        self.authenticate('t4_portal_out', 't4_portal_out')
        tree = self._page('/my')
        self.assertTrue(tree.xpath('//*[contains(@class, "o_portal_my_security")]//a[@href="/web/session/logout?redirect=/"][contains(normalize-space(), "Cerrar sesión")]'))

    def test_brand_user_reaches_the_sales_system_from_my_account(self):
        user = new_test_user(self.env, login='t4_portal_brand', password='t4_portal_brand',
                             groups='base.group_portal', website_id=False)
        self.brands[0].partner_id = user.partner_id
        self.authenticate('t4_portal_brand', 't4_portal_brand')
        tree = self._page('/my')
        link = tree.xpath('//*[contains(@class, "t4-portal-sales-system")]//a[@href="https://conceptstore.method.cl"]')
        self.assertTrue(link)
        self.assertEqual(link[0].get('target'), '_blank')

    def test_shopper_without_a_brand_has_no_sales_system_link(self):
        new_test_user(self.env, login='t4_portal_shopper', password='t4_portal_shopper',
                      groups='base.group_portal', website_id=False)
        self.authenticate('t4_portal_shopper', 't4_portal_shopper')
        tree = self._page('/my')
        self.assertFalse(tree.xpath('//a[@href="https://conceptstore.method.cl"]'))

    def test_administrator_reaches_the_sales_system_from_my_account(self):
        new_test_user(self.env, login='t4_portal_admin', password='t4_portal_admin',
                      groups='base.group_system', website_id=False)
        self.authenticate('t4_portal_admin', 't4_portal_admin')
        tree = self._page('/my')
        self.assertTrue(tree.xpath('//*[contains(@class, "t4-portal-sales-system")]//a[@href="https://conceptstore.method.cl"]'))

    # -- Backend field (T057) -------------------------------------------------

    def test_materials_care_is_on_the_product_form(self):
        arch = self.env['product.template'].get_view(view_type='form')['arch']
        self.assertIn('t4_materials_care', arch)

    # -- Other website --------------------------------------------------------

    def test_other_website_keeps_native_product_page(self):
        self.website_taller4.domain = False
        self.website_other.domain = self.base_url()
        tree = self._page(self.product_main.website_url)
        self.assertFalse(tree.xpath(PAGE_XPATH))
        self.assertTrue(tree.xpath('//*[@id="product_detail"]'))
        self.assertFalse(tree.xpath('//*[contains(@class, "t4-wish-toggle")]'))
        self.assertFalse(self._json('/t4/wishlist/remove', product_id=self.product_main.product_variant_ids[0].id))
