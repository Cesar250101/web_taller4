from odoo.tests import tagged

from .common import T4TransactionCase, TINY_PNG


@tagged('post_install', '-at_install')
class TestBrandsRotated(T4TransactionCase):
    """FR-013 / FR-032, research.md R3: ``website._t4_brands_rotated``."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        env = cls.env
        owner = env.user
        Brand = env['method_minori.marcas']
        cls.brand_inactive = Brand.create({
            'name': 'T4 Test Brand Inactive',
            'user_id': owner.id,
            'partner_id': owner.partner_id.id,
            'marca_imagen': TINY_PNG,
            'active': False,
        })
        cls.brand_no_logo = Brand.create({
            'name': 'T4 Test Brand No Logo',
            'user_id': owner.id,
            'partner_id': owner.partner_id.id,
        })
        # A brand with a logo whose only published product lives under
        # another top category ("Hombre").
        cls.brand_hombre = Brand.create({
            'name': 'T4 Test Brand Hombre',
            'user_id': owner.id,
            'partner_id': owner.partner_id.id,
            'marca_imagen': TINY_PNG,
        })
        cls.categ_hombre = env['product.public.category'].create({'name': 'Hombre'})
        env['product.template'].create({
            'name': 'T4 Test Product Hombre',
            'type': 'consu',
            'sale_ok': True,
            'list_price': 9990,
            'is_published': True,
            'website_id': False,
            'marca_id': cls.brand_hombre.id,
            'public_categ_ids': [(6, 0, [cls.categ_hombre.id])],
        })

    def _expected_sorted(self):
        return self.env['method_minori.marcas'].sudo().search([
            ('marca_imagen', '!=', False),
            ('company_id', '=', self.website_taller4.company_id.id),
        ], order='name asc, id asc')

    def test_only_active_brands_with_logo(self):
        brands = self.website_taller4._t4_brands_rotated(offset=0)
        self.assertIn(self.brands[0], brands)
        self.assertIn(self.brands[1], brands)
        self.assertIn(self.brand_hombre, brands)
        self.assertNotIn(self.brand_inactive, brands)
        self.assertNotIn(self.brand_no_logo, brands)
        self.assertEqual(brands, self._expected_sorted())

    def test_only_brands_of_the_website_company(self):
        company = self.env['res.company'].sudo().search(
            [('id', '!=', self.website_taller4.company_id.id)], limit=1)
        if not company:
            self.skipTest('Needs a second company')
        foreign = self.env['method_minori.marcas'].create({
            'name': 'T4 Test Brand Foreign',
            'user_id': self.env.user.id,
            'partner_id': self.env.user.partner_id.id,
            'marca_imagen': TINY_PNG,
            'company_id': company.id,
        })
        brands = self.website_taller4._t4_brands_rotated(offset=0, require_logo=False)
        self.assertIn(self.brands[0], brands)
        self.assertNotIn(foreign, brands)

    def test_rotation_keeps_relative_order(self):
        expected = self._expected_sorted()
        count = len(expected)
        self.assertGreaterEqual(count, 3)
        firsts = set()
        for offset in range(count):
            rotated = self.website_taller4._t4_brands_rotated(offset=offset)
            self.assertEqual(len(rotated), count)
            # A rotation of the sorted list: same cyclic sequence.
            self.assertEqual(rotated.ids, expected.ids[offset:] + expected.ids[:offset])
            firsts.add(rotated[0].id)
        self.assertEqual(len(firsts), count, 'Every brand must be able to go first')

    def test_random_offset_changes_first_brand(self):
        import random
        rng = random.Random(4)
        firsts = {
            self.website_taller4._t4_brands_rotated(rng=rng)[0].id
            for _i in range(30)
        }
        self.assertGreater(len(firsts), 1)

    def test_category_filter(self):
        brands = self.website_taller4._t4_brands_rotated(category=self.categ_mujer, offset=0)
        self.assertEqual(set(brands.ids), set(self.brands.ids))
        brands = self.website_taller4._t4_brands_rotated(category=self.categ_hombre, offset=0)
        self.assertEqual(brands, self.brand_hombre)

    def test_category_filter_ignores_unpublished(self):
        self.env['product.template'].search([('marca_id', '=', self.brand_hombre.id)]).is_published = False
        brands = self.website_taller4._t4_brands_rotated(category=self.categ_hombre, offset=0)
        self.assertFalse(brands)
