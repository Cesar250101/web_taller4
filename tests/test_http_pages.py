from lxml import html as lxml_html

from odoo.tests import tagged

from .common import T4HttpCase


@tagged('post_install', '-at_install')
class TestHttpBrandLogo(T4HttpCase):
    """contracts/routes.md: ``/t4/marca/<id>/logo``."""

    def test_logo_of_active_brand(self):
        response = self.url_open('/t4/marca/%s/logo' % self.brands[0].id)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.headers.get('Content-Type', '').startswith('image/'))
        self.assertIn('max-age', response.headers.get('Cache-Control', ''))
        self.assertTrue(response.content.startswith(b'\x89PNG'))

    def test_logo_of_inactive_brand_is_404(self):
        self.brands[1].active = False
        response = self.url_open('/t4/marca/%s/logo' % self.brands[1].id)
        self.assertEqual(response.status_code, 404)

    def test_logo_of_missing_brand_is_404(self):
        response = self.url_open('/t4/marca/%s/logo' % 999999999)
        self.assertEqual(response.status_code, 404)

    def test_logo_without_image_is_404(self):
        self.brands[1].marca_imagen = False
        response = self.url_open('/t4/marca/%s/logo' % self.brands[1].id)
        self.assertEqual(response.status_code, 404)


@tagged('post_install', '-at_install')
class TestHttpLayout(T4HttpCase):
    """US1 layout (FR-002..FR-007, FR-029, FR-036): header, side menu,
    mega-menu, footer and cookie bar on Taller4 only."""

    def setUp(self):
        super().setUp()
        self.website_other.domain = False
        self.website_taller4.domain = self.base_url()

    def _fetch(self, url='/shop'):
        response = self.url_open(url)
        self.assertEqual(response.status_code, 200, 'GET %s' % url)
        return response.text, lxml_html.fromstring(response.text)

    def test_header_side_menu_mega_menu_footer(self):
        page, tree = self._fetch()
        self.assertEqual(len(tree.xpath('//header[contains(@class, "t4-header")]')), 1)
        self.assertTrue(tree.xpath('//*[@id="t4_side_menu"][contains(@class, "offcanvas")]'))
        self.assertTrue(tree.xpath('//*[contains(@class, "t4-mega-menu")]'))
        self.assertEqual(len(tree.xpath('//footer[contains(@class, "t4-footer")]')), 1)
        # The native header and footer are not rendered on Taller4.
        self.assertFalse(tree.xpath('//*[@id="top_menu"]'))
        self.assertFalse(tree.xpath('//div[contains(@class, "o_footer_copyright")]'))
        # Top menu, in order (FR-003).
        labels = [' '.join(a.text_content().split()) for a in tree.xpath(
            '//nav[contains(@class, "t4-topnav")]//*[contains(@class, "t4-topnav-link")]')]
        self.assertEqual(labels, ['LO NUEVO', 'CATEGORÍAS', 'MARCAS', 'OFERTAS', 'SÉ PARTE'])
        self.assertTrue(tree.xpath('//a[@href="/shop?ofertas=1"]'))
        # Cart count keeps the native class so native JS updates it.
        self.assertTrue(tree.xpath('//header//*[contains(@class, "my_cart_quantity")]'))
        # Mega-menu built from the public category tree (2 levels).
        mega = tree.xpath('//*[contains(@class, "t4-mega-menu")]')[0]
        mega_text = mega.text_content()
        self.assertIn('Mujer', mega_text)
        self.assertIn('Sweaters y polerones', mega_text)
        # Side menu entries (FR-004).
        side_text = ' '.join(tree.xpath('//*[@id="t4_side_menu"]')[0].text_content().split())
        for label in ('Inicio', 'Lo nuevo', 'Categorías', 'Marcas', 'Ofertas',
                      'Sé parte', 'Nosotros', 'Contacto', 'Mi cuenta'):
            self.assertIn(label.upper(), side_text.upper())

    def test_home_renders_taller4_layout(self):
        page, tree = self._fetch('/')
        for marker in ('t4-header', 't4_side_menu', 't4-mega-menu', 't4-footer'):
            self.assertIn(marker, page)
        self.assertFalse(tree.xpath('//*[@id="top_menu"]'))

    def test_active_top_menu_entry(self):
        _page, tree = self._fetch('/marcas')
        active = tree.xpath('//nav[contains(@class, "t4-topnav")]//*[contains(@class, "t4-topnav-link")][contains(@class, "active")]')
        self.assertEqual([' '.join(a.text_content().split()) for a in active], ['MARCAS'])

    def test_community_icon_follows_setting(self):
        self.website_taller4.t4_community_url = False
        page, _tree = self._fetch()
        self.assertNotIn('t4-community-link', page)
        self.website_taller4.t4_community_url = 'https://proveedores.example.com/login'
        page, tree = self._fetch()
        self.assertTrue(tree.xpath('//header//a[contains(@class, "t4-community-link")][@href="https://proveedores.example.com/login"]'))

    def test_footer_company_data_without_placeholders(self):
        company = self.website_taller4.company_id
        company.vat = False
        page, tree = self._fetch()
        footer = tree.xpath('//footer[contains(@class, "t4-footer")]')[0]
        footer_text = footer.text_content()
        self.assertIn(company.name, footer_text)
        self.assertNotIn('RUT', footer_text.split('©')[-1])
        self.assertNotIn('[', footer_text)
        self.assertNotIn('XX', footer_text)
        self.assertTrue(footer.xpath('.//form[@action="/t4/newsletter"]'))
        for label in ('TIENDA', 'AYUDA Y LEGAL', 'CONTACTO', 'Webpay', 'Mercado Pago'):
            self.assertIn(label, footer_text)

    def test_cookie_bar_restyled(self):
        self.website_taller4.cookies_bar = True
        page, tree = self._fetch()
        bar = tree.xpath('//*[@id="website_cookies_bar"]')
        self.assertTrue(bar)
        bar_text = bar[0].text_content()
        self.assertIn('Aceptar', bar_text)
        self.assertIn('Configurar', bar_text)
        self.assertTrue(bar[0].xpath('.//*[@id="cookies-consent-all"]'))
        self.assertTrue(bar[0].xpath('.//*[@id="cookies-consent-essential"]'))

    def test_other_website_keeps_native_layout(self):
        self.website_taller4.domain = False
        self.website_other.domain = self.base_url()
        self.website_other.cookies_bar = True
        for url in ('/', '/shop'):
            with self.subTest(url=url):
                page, tree = self._fetch(url)
                self.assertTrue(tree.xpath('//*[@id="top_menu"]'))
                self.assertTrue(tree.xpath('//div[contains(@class, "o_footer_copyright")]'))
                self.assertNotIn('t4-header', page)
                self.assertNotIn('t4_side_menu', page)
                self.assertNotIn('t4-mega-menu', page)
                self.assertNotIn('t4-footer', page)
                self.assertNotIn('Configurar', page)


# Home sections, in the order of FR-009 (US1, scenario 1).
HOME_SECTIONS = [
    's_t4_hero', 's_t4_ribbon', 's_t4_new_arrivals', 's_t4_categories',
    's_t4_shop_look', 's_t4_brands', 's_t4_about', 's_t4_store',
    's_t4_join_banner', 's_t4_instagram',
]
REMOVED_SNIPPETS = [
    's_t4_value', 's_t4_top_sellers', 's_t4_newsletter', 's_t4_mid_banner', 's_t4_spotlight',
]


@tagged('post_install', '-at_install')
class TestHttpHome(T4HttpCase):
    """US1 Home (FR-009..FR-014, FR-035, FR-036): ``/taller4`` sections."""

    def setUp(self):
        super().setUp()
        self.website_other.domain = False
        self.website_taller4.domain = self.base_url()

    def _home(self):
        response = self.url_open('/taller4')
        self.assertEqual(response.status_code, 200)
        return response.text, lxml_html.fromstring(response.text)

    @staticmethod
    def _section(tree, name):
        sections = tree.xpath('//*[@id="wrap"]//*[@data-snippet="%s"]' % name)
        return sections[0] if sections else None

    def test_sections_in_order_without_free_shipping(self):
        page, tree = self._home()
        found = [el.get('data-snippet') for el in tree.xpath('//*[@id="wrap"]//*[@data-snippet]')
                 if el.get('data-snippet', '').startswith('s_t4_')]
        self.assertEqual(found, HOME_SECTIONS)
        lowered = page.lower()
        self.assertNotIn('despacho gratis', lowered)
        self.assertNotIn('envío gratis', lowered)
        # Mockup placeholders are never shown literally (FR-036).
        for placeholder in ('XX.XXX', '[Marca]', 'XXXX'):
            self.assertNotIn(placeholder, page)

    def test_hero_has_three_slides_and_controls(self):
        _page, tree = self._home()
        hero = self._section(tree, 's_t4_hero')
        self.assertEqual(len(hero.xpath('.//*[contains(concat(" ", normalize-space(@class), " "), " t4-hero-slide ")]')), 3)
        self.assertEqual(len(hero.xpath('.//*[@data-hero-dot]')), 3)
        self.assertTrue(hero.xpath('.//*[@data-hero-prev]'))
        self.assertTrue(hero.xpath('.//*[@data-hero-next]'))
        text = hero.text_content()
        self.assertIn('VER LO NUEVO', text)
        self.assertIn('VER CATEGORÍAS', text)

    def test_ribbon_uses_marquee(self):
        _page, tree = self._home()
        ribbon = self._section(tree, 's_t4_ribbon')
        self.assertTrue(ribbon.xpath('.//*[contains(@class, "t4-marquee")]'))
        text = ribbon.text_content().upper()
        self.assertIn('WEBPAY', text)
        self.assertIn('LUIS PASTEUR 6677', text)

    def test_new_arrivals_list_new_products_with_real_price(self):
        ribbon = self.env['product.ribbon'].create({
            'html': 'Nuevo', 'tipo': 'nuevo',
            'bg_color': '#FFFFFF', 'text_color': '#000000',
        })
        new_products = self.products[:5]
        new_products.write({'website_ribbon_id': ribbon.id})
        _page, tree = self._home()
        section = self._section(tree, 's_t4_new_arrivals')
        cards = section.xpath('.//*[contains(@class, "t4-product-card")]')
        self.assertEqual(len(cards), 4)
        names = {' '.join(c.xpath('.//*[contains(@class, "t4-product-name")]')[0].text_content().split())
                 for c in cards}
        self.assertTrue(names <= set(new_products.mapped('name')))
        for card in cards:
            self.assertIn('NUEVO', card.text_content().upper())
            price = card.xpath('.//*[contains(@class, "t4-product-price")]')[0].text_content()
            self.assertRegex(price, r'\d')
            self.assertNotIn('XX', price)
        self.assertTrue(section.xpath('.//a[@href="/coleccion/nuevo"]'))

    def test_new_arrivals_ignore_products_not_marked_new(self):
        _page, tree = self._home()
        section = self._section(tree, 's_t4_new_arrivals')
        names = ' '.join(section.text_content().split())
        self.assertNotIn('T4 Test Product', names)

    def test_brands_strip_with_logo_and_text_tiles(self):
        brand_a, brand_b = self.brands
        brand_b.marca_imagen = False
        _page, tree = self._home()
        section = self._section(tree, 's_t4_brands')
        self.assertTrue(section.xpath('.//*[contains(@class, "t4-marquee")]'))
        self.assertTrue(section.xpath('.//img[@src="/t4/marca/%s/logo"]' % brand_a.id))
        text_tiles = [' '.join(t.text_content().split()) for t in section.xpath(
            './/*[contains(@class, "t4-brand-tile-text")]')]
        self.assertIn(brand_b.name, text_tiles)
        self.assertTrue(section.xpath('.//a[@href="/marcas"]'))

    def test_static_sections_copy_and_links(self):
        _page, tree = self._home()
        expectations = {
            's_t4_categories': ('Explora por categoría', '/shop'),
            's_t4_shop_look': ('SHOP THE LOOK', None),
            's_t4_about': ('tienda colectiva', '/contacto'),
            's_t4_store': ('Luis Pasteur 6677', None),
            's_t4_join_banner': ('Sé parte de Taller 4', '/se-parte'),
            's_t4_instagram': ('@taller4.cl', None),
        }
        for name, (text, href) in expectations.items():
            with self.subTest(section=name):
                section = self._section(tree, name)
                self.assertIn(text, section.text_content())
                if href:
                    self.assertTrue(section.xpath('.//a[@href="%s"]' % href))

    def test_editor_panel_contract(self):
        from lxml import etree
        arch = self.env.ref('website.snippets')._get_combined_arch()
        panel = arch.xpath('//div[@id="snippet_taller4"]')
        self.assertTrue(panel, etree.tostring(arch)[:200])
        registered = [el.get('t-snippet') for el in panel[0].xpath('.//t[@t-snippet]')]
        self.assertEqual(registered, ['web_taller4.%s' % name for name in HOME_SECTIONS])
        for name in REMOVED_SNIPPETS:
            self.assertFalse(self.env.ref('web_taller4.%s' % name, raise_if_not_found=False), name)
