from pathlib import Path

from odoo.tests import tagged

from .common import T4TransactionCase
from .common import T4HttpCase
from .common import T4_SEARCH_ORDER, t4_search_options
from lxml import html

from odoo.addons.web_taller4.models.website import T4_BRAND_LOGO_FILES


@tagged('post_install', '-at_install')
class TestReferenceDesign(T4TransactionCase):
    """The supplied HTML's imagery with real category destinations."""

    def test_reference_categories_have_images_and_real_destinations(self):
        categories = self.website_taller4._t4_reference_categories()
        self.assertEqual([item['name'] for item in categories],
                         ['Mujer', 'Hombre', 'Deco', 'Accesorios', 'Beauty', 'Regalos'])
        woman = categories[0]
        self.assertIn('/shop/category/', woman['url'])
        self.assertIn('mujer', woman['url'].casefold())
        root = Path(__file__).resolve().parents[1]
        for item in categories:
            path = root / item['image'].removeprefix('/web_taller4/')
            self.assertTrue(path.is_file(), path)

    def test_reference_categories_do_not_change_other_websites(self):
        self.assertEqual(self.website_other._t4_reference_categories(), [])

    def test_reference_arrivals_fall_back_to_real_published_catalog(self):
        products = self.website_taller4._t4_reference_products(limit=4)
        self.assertEqual(len(products), 4)
        self.assertTrue(all(products.mapped('is_published')))
        self.assertTrue(set(products.ids) <= set(self.products.ids))

    def test_contact_form_signature_tracks_the_configured_recipient(self):
        first = self.website_taller4._t4_contact_form_signature()
        self.assertTrue(first)
        self.website_taller4.t4_contact_email = 'changed@example.invalid'
        self.assertNotEqual(first, self.website_taller4._t4_contact_form_signature())

    # -- Brand logos (Assets/Taller4Fotos/Marcas) ----------------------------

    def _brand(self, name):
        return self.env['method_minori.marcas'].create({
            'name': name,
            'user_id': self.env.user.id,
            'partner_id': self.env.user.partner_id.id,
        })

    def test_brand_logo_uses_the_artwork_shipped_with_the_module(self):
        """Brand records have no ``marca_imagen``, so the tile takes the
        artwork supplied with the module, matched by brand name."""
        brand = self._brand('ZOCODIMANI')
        self.assertEqual(self.website_taller4._t4_brand_logo(brand),
                         '/web_taller4/static/src/img/marcas/zoco-di-mani.webp')

    def test_brand_logo_matches_names_regardless_of_case_and_accents(self):
        for name, filename in (
            ('Yo te Cielo', 'yotecielo.webp'),
            ('URKE', 'urke.webp'),
            ('Le Boisé essences', 'le-boise-essences.webp'),
            ('chill happens', 'chill-happens-x-muji.webp'),
        ):
            with self.subTest(brand=name):
                logo = self.website_taller4._t4_brand_logo(self._brand(name))
                self.assertTrue(logo.endswith('/marcas/%s' % filename), logo)

    def test_brand_logo_prefers_the_uploaded_image(self):
        brand = self.brands[0]  # the test fixture gives it a logo image
        self.assertEqual(self.website_taller4._t4_brand_logo(brand),
                         '/t4/marca/%s/logo' % brand.id)

    def test_brand_logo_is_empty_without_artwork_and_off_taller4(self):
        brand = self._brand('T4 Marca Sin Logo')
        self.assertFalse(self.website_taller4._t4_brand_logo(brand))
        self.assertFalse(self.website_other._t4_brand_logo(self._brand('ZOCODIMANI')))

    def test_every_shipped_brand_logo_exists_in_the_module(self):
        root = Path(__file__).resolve().parents[1]
        for filename in T4_BRAND_LOGO_FILES:
            with self.subTest(file=filename):
                path = root / 'static' / 'src' / 'img' / 'marcas' / filename
                self.assertTrue(path.is_file(), path)

    def test_brand_autocomplete_uses_the_shipped_artwork(self):
        """Brands are suggested in the search box with their logo: the shipped
        artwork stands in when the brand has no uploaded image."""
        brand = self._brand('Zoco di Mani')
        options = t4_search_options(displayImage=True)
        _count, details, _fuzzy = self.website_taller4._search_with_fuzzy(
            'products', 'zoco', limit=5, order=T4_SEARCH_ORDER, options=options)
        rows = [detail for detail in details if detail['model'] == 'method_minori.marcas']
        self.assertEqual(len(rows), 1)
        rendered = self.website_taller4._search_render_results(rows, 5)[0]['results_data']
        row = [r for r in rendered if r['id'] == brand.id][0]
        self.assertEqual(row['image_url'], '/web_taller4/static/src/img/marcas/zoco-di-mani.webp')


@tagged('post_install', '-at_install')
class TestHttpReference(T4HttpCase):

    def setUp(self):
        super().setUp()
        self.website_other.domain = False
        self.website_taller4.domain = self.base_url()

    def test_home_uses_supplied_images_and_real_catalog_links(self):
        self.env.flush_all()
        response = self.url_open('/taller4', timeout=90)
        self.assertEqual(response.status_code, 200)
        tree = html.fromstring(response.text)
        cards = tree.xpath('//*[contains(@class,"t4r-catgrid")]/a')
        self.assertEqual(len(cards), 6)
        for card in cards:
            self.assertTrue(card.get('href').startswith('/shop'))
            self.assertIn('/static/src/img/reference/', card.xpath('.//img/@src')[0])
        self.assertTrue(tree.xpath('//header//img[contains(@src,"reference/logo.webp")]'))
        self.assertNotIn('data-t4-demo', response.text)
        self.assertNotIn('data-act=', response.text)
        self.assertNotIn('data:image/', response.text)

    def test_marcas_page_shows_the_shipped_brand_logo(self):
        """The /marcas grid uses the artwork shipped with the module for the
        brands that have no uploaded logo."""
        self.env['method_minori.marcas'].create({
            'name': 'Zoco di Mani',
            'user_id': self.env.user.id,
            'partner_id': self.env.user.partner_id.id,
        })
        self.env.flush_all()
        response = self.url_open('/marcas', timeout=90)
        self.assertEqual(response.status_code, 200)
        tree = html.fromstring(response.text)
        grid = tree.xpath('//*[contains(@class,"t4r-brandgrid")]')
        self.assertEqual(len(grid), 1)
        self.assertTrue(grid[0].xpath('.//img[contains(@src,"marcas/zoco-di-mani.webp")]'))
        # A brand with its own uploaded logo keeps the module route.
        self.assertTrue(grid[0].xpath('.//img[contains(@src,"/t4/marca/%s/logo")]' % self.brands[0].id))

    def test_contact_form_is_signed_for_the_configured_recipient(self):
        """The page form must POST the signature Odoo checks: the recipient is
        a website setting, so the signature cannot come from the company."""
        self.env.flush_all()
        response = self.url_open('/contacto', timeout=90)
        self.assertEqual(response.status_code, 200)
        tree = html.fromstring(response.text)
        forms = tree.xpath('//form[contains(@class,"s_website_form")]')
        self.assertEqual(len(forms), 1)
        form = forms[0]
        self.assertIn('/website/form/', form.get('action'))
        self.assertEqual(form.get('data-model_name'), 'mail.mail')
        self.assertTrue(form.xpath('.//input[@name="csrf_token"]/@value'))
        recipient = form.xpath('.//input[@name="email_to"]/@value')[0]
        self.assertEqual(recipient, self.website_taller4.t4_contact_email)
        self.assertEqual(form.xpath('.//input[@name="website_form_signature"]/@value')[0],
                         self.website_taller4._t4_contact_form_signature())
