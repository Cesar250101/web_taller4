import logging
import math
import unicodedata
from datetime import timedelta

from odoo import api, fields, models
from odoo.osv import expression
from odoo.tools import is_html_empty

_logger = logging.getLogger(__name__)

# Window of the "Más vendido" sort (research.md R4).
T4_SALES_DAYS = 90
# Page size of the Taller4 listings (FR-017).
T4_SHOP_PPG = 12
# Attribute names treated as sizes (filters, "Guía de tallas" link).
T4_SIZE_NAMES = ('talla', 'tallas', 'size')


def t4_normalize(text):
    """Lowercase, accent-free, single-spaced version of ``text``, used for
    the tolerant search (research.md R6). The server runs with
    ``unaccent = False``, so accents are stripped in Python."""
    text = unicodedata.normalize('NFKD', text or '')
    text = ''.join(char for char in text if not unicodedata.combining(char))
    return ' '.join(text.lower().split())


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    t4_sales_qty = fields.Integer(
        string='Unidades vendidas (90 días)',
        default=0,
        index=True,
        copy=False,
        readonly=True,
        help='Unidades vendidas en pedidos de venta y de punto de venta confirmados '
             'de los últimos 90 días. Lo actualiza una acción planificada diaria y '
             'se usa para el orden "Más vendido" de Taller4.',
    )
    t4_search_text = fields.Char(
        string='Texto de búsqueda Taller4',
        compute='_compute_t4_search_text',
        store=True,
        help='Nombre, marca y categorías en minúsculas y sin tildes, para la '
             'búsqueda tolerante de Taller4.',
    )
    t4_materials_care = fields.Html(
        string='Materiales y cuidados',
        translate=True,
        help='Sección "Materiales y cuidados" de la página de producto de Taller4.',
    )

    # ------------------------------------------------------------------
    # Product page (US3, FR-021/FR-022)
    # ------------------------------------------------------------------

    def _t4_breadcrumb_categories(self):
        """Parent chain (root first) of the first public category; empty
        when the product has no category."""
        self.ensure_one()
        return self.public_categ_ids[:1].parents_and_self

    def _t4_has_size_attribute(self):
        """Whether one of the product's selectable attributes is a size."""
        self.ensure_one()
        return any(
            (line.attribute_id.name or '').strip().lower() in T4_SIZE_NAMES
            for line in self.valid_product_template_attribute_line_ids
        )

    def _t4_has_materials_care(self):
        self.ensure_one()
        return not is_html_empty(self.t4_materials_care)

    def _t4_related_products(self, limit=4):
        """Published alternative products ("También te puede gustar")."""
        self.ensure_one()
        return self._get_website_alternative_product().filtered('is_published')[:limit]

    # ------------------------------------------------------------------
    # Tolerant search (FR-020, research.md R6)
    # ------------------------------------------------------------------

    @api.depends('name', 'marca_id.name', 'public_categ_ids.name', 'public_categ_ids.parent_id.name')
    def _compute_t4_search_text(self):
        """Name, brand and category path, in every installed language,
        normalized and without repeated words."""
        langs = [code for code, _name in self.env['res.lang'].get_installed()] or [self.env.lang]
        parts = {record.id: [] for record in self}
        for lang in langs:
            # Brands are not readable by every user (research.md R3).
            for record in self.sudo().with_context(lang=lang):
                categories = record.public_categ_ids
                parts[record.id] += [record.name, record.marca_id.name]
                parts[record.id] += categories.parent_id.mapped('name') + categories.mapped('name')
        for record in self:
            words = t4_normalize(' '.join(filter(None, parts[record.id]))).split()
            record.t4_search_text = ' '.join(dict.fromkeys(words)) or False

    def _search_get_detail(self, website, order, options):
        """Shop filters given by the Taller4 controller in ``options``
        (brands, models, OFERTAS pre-filter) and, on Taller4 only, the
        normalized search field."""
        detail = super()._search_get_detail(website, order, options)
        domains = detail['base_domain']
        if options.get('t4_marca_ids'):
            domains.append([('marca_id', 'in', options['t4_marca_ids'])])
        if options.get('t4_subcateg_ids'):
            domains.append([('public_categ_ids', 'child_of', options['t4_subcateg_ids'])])
        if options.get('t4_ofertas'):
            pricelist = self.env['product.pricelist'].browse(options.get('t4_pricelist_id'))
            domains.append(self._t4_offer_prefilter_domain(pricelist))
        if website._t4_is_taller4():
            detail['search_fields'] = ['t4_search_text'] + detail['search_fields']
            detail['t4_normalize'] = True
        return detail

    def _search_fetch(self, search_detail, search, limit, order):
        if search and search_detail.get('t4_normalize'):
            search = t4_normalize(search)
        return super()._search_fetch(search_detail, search, limit, order)

    # ------------------------------------------------------------------
    # Sale price and OFERTAS (FR-019, research.md R5)
    # ------------------------------------------------------------------

    @api.model
    def _t4_discount_percent(self, list_price, price):
        """Whole percentage (half up) of the discount from ``list_price``
        to ``price``; 0 when there is no discount."""
        if not list_price or list_price <= 0 or price >= list_price:
            return 0
        return int(math.floor((list_price - price) / list_price * 100 + 0.5))

    def _t4_sale_info(self, website, pricelist=None):
        """``{on_sale, percent, list_price, price}`` of this template for
        the website pricelist (prices as shown on the website)."""
        self.ensure_one()
        website_ctx = self.with_context(website_id=website.id)
        pricelist = pricelist or website.with_context(website_id=website.id).get_current_pricelist()
        info = website_ctx._get_combination_info(only_template=True, pricelist=pricelist)
        list_price, price = info['list_price'], info['price']
        on_sale = bool(info.get('has_discounted_price')) and price < list_price
        return {
            'on_sale': on_sale,
            'percent': self._t4_discount_percent(list_price, price) if on_sale else 0,
            'list_price': list_price,
            'price': price,
        }

    def _t4_is_sold_out(self, website):
        """Whether the "AGOTADO" badge applies: a sold-out ribbon, or a
        tracked product that cannot be ordered and has no free quantity in
        the website warehouse. The stock rule needs ``website_sale_stock``."""
        self.ensure_one()
        product = self.sudo()
        if product.website_ribbon_id.tipo in ('agotado', 'fuera_stock'):
            return True
        if ('allow_out_of_stock_order' not in product._fields
                or product.type != 'product' or product.allow_out_of_stock_order
                or product.has_dynamic_attributes()):
            return False
        variants = product.product_variant_ids.with_context(
            warehouse=website._get_warehouse_available())
        return bool(variants) and all(variant.free_qty <= 0 for variant in variants)

    @api.model
    def _t4_offer_prefilter_domain(self, pricelist):
        """Products that a currently valid item of ``pricelist`` may
        discount. It is a cheap SQL pre-filter: the prices are confirmed
        afterwards by ``_t4_offer_products``."""
        pricelist = pricelist.sudo()
        if not pricelist:
            return expression.FALSE_DOMAIN
        now = fields.Datetime.now()
        items = pricelist.item_ids.filtered(
            lambda item: (not item.date_start or item.date_start <= now)
            and (not item.date_end or item.date_end >= now))
        if any(item.applied_on == '3_global' for item in items):
            return []
        template_ids = items.filtered(lambda i: i.applied_on == '1_product').product_tmpl_id.ids
        template_ids += items.filtered(lambda i: i.applied_on == '0_product_variant').product_id.product_tmpl_id.ids
        category_ids = items.filtered(lambda i: i.applied_on == '2_product_category').categ_id.ids
        domains = []
        if template_ids:
            domains.append([('id', 'in', template_ids)])
        if category_ids:
            domains.append([('categ_id', 'child_of', category_ids)])
        return expression.OR(domains) if domains else expression.FALSE_DOMAIN

    @api.model
    def _t4_offer_products(self, website, pricelist, products):
        """The ``products`` that are on sale right now (OFERTAS)."""
        candidates = products.filtered_domain(self._t4_offer_prefilter_domain(pricelist))
        return candidates.filtered(lambda p: p._t4_sale_info(website, pricelist)['on_sale'])

    # ------------------------------------------------------------------
    # "Más vendido" (research.md R4)
    # ------------------------------------------------------------------

    @api.model
    def _t4_sale_sales_qty(self, cutoff):
        """``{template_id: units}`` of confirmed sale order lines since
        ``cutoff``."""
        groups = self.env['sale.order.line'].sudo().read_group(
            [('state', 'in', ('sale', 'done')), ('order_id.date_order', '>=', cutoff),
             ('product_id', '!=', False)],
            ['product_id', 'product_uom_qty:sum'], ['product_id'])
        return self._t4_qty_by_template(groups, 'product_uom_qty')

    @api.model
    def _t4_pos_sales_qty(self, cutoff):
        """``{template_id: units}`` of paid POS lines since ``cutoff``; empty
        when Point of Sale is not installed."""
        if 'pos.order.line' not in self.env:
            return {}
        groups = self.env['pos.order.line'].sudo().read_group(
            [('order_id.state', 'in', ('paid', 'done', 'invoiced')),
             ('order_id.date_order', '>=', cutoff), ('product_id', '!=', False)],
            ['product_id', 'qty:sum'], ['product_id'])
        return self._t4_qty_by_template(groups, 'qty')

    @api.model
    def _t4_qty_by_template(self, groups, qty_field):
        variants = self.env['product.product'].sudo().with_context(active_test=False).browse(
            [group['product_id'][0] for group in groups])
        template_of = {variant.id: variant.product_tmpl_id.id for variant in variants}
        result = {}
        for group in groups:
            template_id = template_of.get(group['product_id'][0])
            if template_id:
                result[template_id] = result.get(template_id, 0) + (group[qty_field] or 0)
        return result

    @api.model
    def _t4_cron_update_sales_qty(self):
        """Daily cron: write ``t4_sales_qty`` from the last 90 days of sale
        and POS lines; templates without sales go back to 0."""
        cutoff = fields.Datetime.now() - timedelta(days=T4_SALES_DAYS)
        totals = self._t4_sale_sales_qty(cutoff)
        for template_id, qty in self._t4_pos_sales_qty(cutoff).items():
            totals[template_id] = totals.get(template_id, 0) + qty
        targets = {template_id: max(int(round(qty)), 0) for template_id, qty in totals.items()}
        Template = self.sudo().with_context(active_test=False)
        stale = Template.search([('t4_sales_qty', '!=', 0), ('id', 'not in', list(targets))])
        stale.write({'t4_sales_qty': 0})
        by_qty = {}
        for template_id, qty in targets.items():
            by_qty.setdefault(qty, []).append(template_id)
        for qty, template_ids in by_qty.items():
            Template.browse(template_ids).exists().filtered(lambda t: t.t4_sales_qty != qty).write({'t4_sales_qty': qty})
        _logger.info('web_taller4: t4_sales_qty updated for %s templates (%s reset to 0)', len(targets), len(stale))
        return True

    # ------------------------------------------------------------------
    # 16.0.2.0.2 post-migration (T054). Idempotent and logged.
    # ------------------------------------------------------------------

    @api.model
    def _t4_upgrade_listing(self):
        """Taller4 page size 12, fill any missing ``t4_search_text`` and
        compute ``t4_sales_qty`` once. Returns what changed."""
        result = {'ppg_set': False, 'search_text_filled': 0, 'sales_qty_initialized': 0}
        # PostgreSQL sorts NULL before numbers in descending order. Products
        # created before the default was defined must have an actual zero,
        # otherwise they precede the best sellers despite the ORM reading 0.
        unset = self.sudo().with_context(active_test=False).search([('t4_sales_qty', '=', False)])
        result['sales_qty_initialized'] = len(unset)
        unset.write({'t4_sales_qty': 0})
        websites = self.env['website'].sudo().search([]).filtered(lambda w: w._t4_is_taller4())
        for website in websites:
            if website.shop_ppg != T4_SHOP_PPG:
                _logger.info('web_taller4: shop_ppg of website %s set from %s to %s',
                             website.id, website.shop_ppg, T4_SHOP_PPG)
                website.shop_ppg = T4_SHOP_PPG
                result['ppg_set'] = True
            else:
                _logger.info('web_taller4: shop_ppg of website %s already %s, skipped', website.id, T4_SHOP_PPG)
        missing = self.sudo().with_context(active_test=False).search([('t4_search_text', '=', False)])
        if missing:
            missing._compute_t4_search_text()
            missing.flush_recordset(['t4_search_text'])
            result['search_text_filled'] = len(missing.filtered('t4_search_text'))
        _logger.info('web_taller4: t4_search_text filled for %s templates', result['search_text_filled'])
        self._t4_cron_update_sales_qty()
        return result
