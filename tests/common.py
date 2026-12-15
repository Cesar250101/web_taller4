"""Shared test fixture for web_taller4.

Creates (or reuses) the Taller4 website, a second website named "Other",
a 2-level public category tree, 2 brands with logos, 15 published products
with brand, category and the Color / Talla / Material attributes, and a
pricelist that shows the public price with a discount.
"""
from odoo.tests.common import HttpCase, TransactionCase

# 1x1 transparent PNG, enough for a brand logo.
TINY_PNG = (
    b'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk'
    b'YPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=='
)


def t4_search_options(**extra):
    """Minimal options for ``website._search_with_fuzzy`` on products, as the
    shop builds them, without the rendering parts."""
    options = {
        'displayDescription': False,
        'displayDetail': False,
        'displayExtraDetail': False,
        'displayExtraLink': False,
        'displayImage': False,
        'allowFuzzy': True,
    }
    options.update(extra)
    return options


T4_SEARCH_ORDER = 'is_published desc, website_sequence asc, id desc'


class T4FixtureMixin:

    @classmethod
    def _t4_setup_fixture(cls):
        env = cls.env
        Website = env['website']

        cls.website_taller4 = Website.search([('name', '=', 'Taller4')], limit=1) \
            or Website.create({'name': 'Taller4'})
        cls.website_other = Website.create({'name': 'Other'})
        # Mirror the 16.0.2.0.0 migration for the website created here, so the
        # isolation checks never depend on the migration having run.
        Website._t4_disable_wishlist_on_other_websites(cls.website_other)

        PublicCategory = env['product.public.category']
        cls.categ_mujer = PublicCategory.create({'name': 'Mujer'})
        cls.categ_sweaters = PublicCategory.create({
            'name': 'Sweaters y polerones',
            'parent_id': cls.categ_mujer.id,
        })

        brand_owner = env.user
        cls.brands = env['method_minori.marcas'].create([{
            'name': name,
            'user_id': brand_owner.id,
            'partner_id': brand_owner.partner_id.id,
            'marca_imagen': TINY_PNG,
        } for name in ('T4 Test Brand A', 'T4 Test Brand B')])

        Attribute = env['product.attribute']
        cls.attr_color = Attribute.create({
            'name': 'Color',
            'display_type': 'color',
            'create_variant': 'always',
            'value_ids': [
                (0, 0, {'name': 'Negro', 'html_color': '#000000'}),
                (0, 0, {'name': 'Crudo', 'html_color': '#F2EDE4'}),
            ],
        })
        cls.attr_size = Attribute.create({
            'name': 'Talla',
            'display_type': 'radio',
            'create_variant': 'always',
            'value_ids': [(0, 0, {'name': 'S'}), (0, 0, {'name': 'M'})],
        })
        cls.attr_material = Attribute.create({
            'name': 'Material',
            'display_type': 'radio',
            'create_variant': 'no_variant',
            'value_ids': [(0, 0, {'name': 'Algodón'})],
        })

        product_vals = []
        for index in range(15):
            product_vals.append({
                'name': 'T4 Test Product %02d' % (index + 1),
                'type': 'consu',
                'sale_ok': True,
                'list_price': 10000 + index * 1000,
                'is_published': True,
                'website_id': False,
                'marca_id': cls.brands[index % 2].id,
                'public_categ_ids': [(6, 0, [cls.categ_sweaters.id])],
                'attribute_line_ids': [
                    (0, 0, {'attribute_id': attr.id, 'value_ids': [(6, 0, attr.value_ids.ids)]})
                    for attr in (cls.attr_color, cls.attr_size, cls.attr_material)
                ],
            })
        cls.products = env['product.template'].create(product_vals)

        cls.pricelist_discount = env['product.pricelist'].create({
            'name': 'T4 Test Discount',
            'discount_policy': 'without_discount',
            # Follow the product's company: local modules may give products a
            # default company, and pricelist items enforce company consistency.
            'company_id': cls.products[0].company_id.id,
            'item_ids': [(0, 0, {
                'applied_on': '1_product',
                'product_tmpl_id': cls.products[0].id,
                'compute_price': 'percentage',
                'percent_price': 20.0,
            })],
        })


class T4TransactionCase(T4FixtureMixin, TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._t4_setup_fixture()


class T4HttpCase(T4FixtureMixin, HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._t4_setup_fixture()
