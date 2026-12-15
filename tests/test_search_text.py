import logging

from odoo.tests import TransactionCase, tagged

from .common import T4_SEARCH_ORDER, T4TransactionCase, t4_search_options

_logger = logging.getLogger(__name__)

# SC-003 / quickstart check 6: query -> name of the intended product.
SC003_QUERIES = [
    ('chaketa', 'Chaqueta de lana'),
    ('anteojo', 'Anteojos de sol'),
    ('ceramica', 'Taza de cerámica'),
    ('CARDIGAN', 'Cárdigan de punto'),
    ('sandalia', 'Sandalias de cuero'),
    ('polerón', 'Polerón canguro'),
    ('aros', 'Aros de plata'),
    ('vela', 'Vela aromática'),
    ('bikini', 'Bikini rayado'),
    ('pijama', 'Pijama de lino'),
]


def _taller4_search(website, term):
    """First results page (12) of the Taller4 product search for ``term``."""
    _count, details, _fuzzy = website._search_with_fuzzy(
        'products_only', term, limit=None, order=T4_SEARCH_ORDER, options=t4_search_options())
    return details[0]['results'][:12]


@tagged('post_install', '-at_install')
class TestSearchText(T4TransactionCase):
    """FR-020 / research.md R6: ``product.template.t4_search_text`` and the
    Taller4 search tolerant to accents, case and typos."""

    def setUp(self):
        super().setUp()
        self.website = self.website_taller4.with_context(website_id=self.website_taller4.id)
        self.categ_probe = self.env['product.public.category'].create({'name': 'Cerámica y Decoración'})

    def _product(self, name, **vals):
        values = {
            'name': name,
            'type': 'consu',
            'sale_ok': True,
            'is_published': True,
            'website_id': False,
            'list_price': 5000,
            'public_categ_ids': [(6, 0, [self.categ_probe.id])],
        }
        values.update(vals)
        return self.env['product.template'].create(values)

    def test_search_text_is_lowercase_accent_free_with_brand_and_category(self):
        product = self._product('Chaqueta Acolchada Ñandú', marca_id=self.brands[0].id,
                                public_categ_ids=[(6, 0, [self.categ_sweaters.id])])
        text = product.t4_search_text
        self.assertEqual(text, text.lower())
        self.assertNotRegex(text, '[áéíóúñüÁÉÍÓÚÑÜ]')
        self.assertIn('chaqueta acolchada nandu', text)
        self.assertIn('t4 test brand a', text)
        self.assertIn('sweaters y polerones', text)
        self.assertIn('mujer', text)

    def test_search_text_recomputes_on_name_brand_and_category_changes(self):
        product = self._product('Polerón Básico')
        self.assertIn('poleron basico', product.t4_search_text)
        self.assertIn('ceramica y decoracion', product.t4_search_text)

        product.name = 'Sweater Único'
        self.assertIn('sweater unico', product.t4_search_text)
        self.assertNotIn('poleron basico', product.t4_search_text)

        product.marca_id = self.brands[1]
        self.assertIn('t4 test brand b', product.t4_search_text)
        self.brands[1].name = 'Marca Ñuñoa'
        self.assertIn('marca nunoa', product.t4_search_text)

        product.public_categ_ids = [(6, 0, [self.categ_sweaters.id])]
        self.assertIn('sweaters y polerones', product.t4_search_text)
        self.assertNotIn('ceramica', product.t4_search_text)
        self.categ_mujer.name = 'Mujeres Únicas'
        self.assertIn('mujeres unicas', product.t4_search_text)

    def test_taller4_search_ignores_accents_case_and_typos(self):
        chaqueta = self._product('Chaqueta de lana')
        anteojos = self._product('Anteojos de sol')
        ceramica = self._product('Taza de Cerámica')
        for term, product in (('chaketa', chaqueta), ('ANTEOJO', anteojos), ('ceramica', ceramica)):
            with self.subTest(term=term):
                self.assertIn(product, _taller4_search(self.website, term))

    def test_taller4_search_finds_brand_names(self):
        self.products[4].marca_id = self.brands[0]
        self.brands[0].name = 'Zoco di Maní'
        self.assertIn(self.products[4], _taller4_search(self.website, 'mani'))

    def test_other_website_search_detail_is_native(self):
        other = self.website_other.with_context(website_id=self.website_other.id)
        detail = self.env['product.template']._search_get_detail(other, T4_SEARCH_ORDER, t4_search_options())
        self.assertNotIn('t4_search_text', detail['search_fields'])
        detail = self.env['product.template']._search_get_detail(self.website, T4_SEARCH_ORDER, t4_search_options())
        self.assertIn('t4_search_text', detail['search_fields'])

    def test_brands_are_searchable_on_taller4_only(self):
        """Brands appear in the Taller4 "products" search (autocomplete) with
        their logo and listing link, and only name, link and logo are given."""
        brand = self.brands[0]
        brand.name = 'Amelia & Gómez'
        _count, details, _fuzzy = self.website._search_with_fuzzy(
            'products', 'gomez', limit=5, order='name asc', options=t4_search_options(displayImage=True))
        brand_details = [d for d in details if d['model'] == 'method_minori.marcas']
        self.assertEqual(len(brand_details), 1)
        self.assertIn(brand.id, brand_details[0]['results'].ids)
        rendered = self.website._search_render_results(brand_details, 5)[0]['results_data']
        row = [r for r in rendered if r['id'] == brand.id][0]
        self.assertEqual(row['website_url'], '/shop?marca_ids=%s' % brand.id)
        self.assertEqual(row['image_url'], '/t4/marca/%s/logo' % brand.id)
        self.assertFalse(set(row) - {'id', 'name', 'website_url', 'image_url', '_fa', '_mapping'})

        other = self.website_other.with_context(website_id=self.website_other.id)
        _count, details, _fuzzy = other._search_with_fuzzy(
            'products', 'gomez', limit=5, order='name asc', options=t4_search_options())
        self.assertFalse([d for d in details if d['model'] == 'method_minori.marcas'])

    def test_categories_match_without_accents_on_taller4(self):
        _count, details, _fuzzy = self.website._search_with_fuzzy(
            'products', 'decoracion', limit=5, order='name asc', options=t4_search_options())
        categories = [d for d in details if d['model'] == 'product.public.category'][0]['results']
        self.assertIn(self.categ_probe, categories)


@tagged('post_install', '-at_install')
class TestSearchSC003(TransactionCase):
    """SC-003: 9 of 10 test searches with a typo or a missing accent return
    the intended product on the first results page. Own catalog (no shared
    fixture), so ranking noise from other test products does not hide the
    tolerance being measured."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Website = cls.env['website']
        taller4 = Website.search([('name', '=', 'Taller4')], limit=1) or Website.create({'name': 'Taller4'})
        cls.website = taller4.with_context(website_id=taller4.id)
        categ = cls.env['product.public.category'].create({'name': 'Prueba SC-003'})
        cls.products = cls.env['product.template'].create([{
            'name': name,
            'type': 'consu',
            'sale_ok': True,
            'is_published': True,
            'website_id': False,
            'list_price': 9990,
            'public_categ_ids': [(6, 0, [categ.id])],
        } for _term, name in SC003_QUERIES])

    def test_sc003_queries(self):
        by_name = {p.name: p for p in self.products}
        passed = []
        for term, name in SC003_QUERIES:
            if by_name[name] in _taller4_search(self.website, term):
                passed.append(term)
        _logger.info('SC-003: %s of %s queries pass (%s)', len(passed), len(SC003_QUERIES), passed)
        self.assertGreaterEqual(len(passed), 9, 'SC-003 queries passing: %s' % passed)
