import logging
import random

from odoo import api, fields, models

_logger = logging.getLogger(__name__)

TALLER4_WEBSITE_NAME = 'Taller4'

# Modules that are new on the target databases and whose frontend views must
# stay switched off on every non-Taller4 website (research.md R2).
T4_SWITCHED_OFF_MODULES = ('website_sale_wishlist',)

# Editor-only parents: not frontend markup, left untouched.
T4_EDITOR_TEMPLATES = ('website.snippet_options', 'website.snippets')


class Website(models.Model):
    _inherit = 'website'

    t4_community_url = fields.Char(
        string='URL Comunidad T.4',
        help='Destino del ícono Comunidad T.4 en el encabezado de Taller4. '
             'Si está vacío, el ícono no se muestra.',
    )
    t4_contact_email = fields.Char(
        string='Correo de contacto Taller4',
        default='contacto@taller4.cl',
        help='Destinatario de los formularios "Sé parte" y "Escríbenos".',
    )

    def _t4_is_taller4(self):
        """Guard for every Taller4-only override (research.md R1)."""
        self.ensure_one()
        return self.name == TALLER4_WEBSITE_NAME

    def _t4_brands_rotated(self, category=None, offset=None, rng=None, require_logo=True):
        """Active brands sorted by name, rotated by an offset (research.md R3).

        The rotation keeps the relative alphabetical order while every brand
        can reach the first position. ``offset`` forces the rotation; when it
        is not given, it is drawn from ``rng`` (``random`` by default) so
        tests can seed it. ``category`` keeps only brands with published
        products under that public category (``child_of``). Brands are read
        with sudo: public users cannot read ``method_minori.marcas``.
        """
        self.ensure_one()
        domain = [('active', '=', True)]
        if require_logo:
            domain.append(('marca_imagen', '!=', False))
        if category:
            product_domain = self.sale_product_domain() + [
                ('is_published', '=', True),
                ('marca_id', '!=', False),
                ('public_categ_ids', 'child_of', category.id),
            ]
            groups = self.env['product.template'].sudo().read_group(
                product_domain, ['marca_id'], ['marca_id'])
            domain.append(('id', 'in', [g['marca_id'][0] for g in groups if g['marca_id']]))
        brands = self.env['method_minori.marcas'].sudo().search(domain, order='name asc, id asc')
        if not brands:
            return brands
        if offset is None:
            offset = (rng or random).randrange(len(brands))
        offset %= len(brands)
        return brands[offset:] + brands[:offset]

    def _t4_category_tree(self):
        """Two-level public category tree of this website for the header
        mega-menu and side menu: ``[(top_category, children), ...]``.
        Read with sudo; only the names and ids are rendered."""
        self.ensure_one()
        Category = self.env['product.public.category'].sudo()
        tops = Category.search(self.website_domain() + [('parent_id', '=', False)])
        return [(top, top.child_id.filtered_domain(self.website_domain())) for top in tops]

    @api.model
    def _t4_nav_active(self, path, ofertas=False):
        """Key of the top-menu entry matching the request path (FR-003).
        ``ofertas`` is true when the ``ofertas`` query parameter is set."""
        path = path or ''
        if path.startswith('/coleccion/nuevo'):
            return 'nuevo'
        if path.startswith('/marcas'):
            return 'marcas'
        if path.startswith('/se-parte'):
            return 'se_parte'
        if path.startswith('/shop'):
            if ofertas:
                return 'ofertas'
            return 'categorias'
        return ''

    @api.model
    def _t4_switched_off_views(self):
        """Generic frontend views of the new dependencies that inherit a
        ``website.*`` or ``website_sale.*`` template."""
        data = self.env['ir.model.data'].sudo().search([
            ('module', 'in', T4_SWITCHED_OFF_MODULES),
            ('model', '=', 'ir.ui.view'),
        ])
        views = self.env['ir.ui.view'].sudo().with_context(active_test=False).browse(data.mapped('res_id')).exists()
        return views.filtered(
            lambda v: v.type == 'qweb'
            and not v.website_id
            and v.inherit_id
            and (v.inherit_id.key or '').split('.')[0] in ('website', 'website_sale')
            and v.inherit_id.key not in T4_EDITOR_TEMPLATES
        ).sorted('id')

    @api.model
    def _t4_disable_wishlist_on_other_websites(self, websites=None):
        """Create, for each non-Taller4 website, an inactive website-specific
        copy (COW) of each view returned by ``_t4_switched_off_views``.

        A website that already has an active specific copy (Odoo creates one
        at install time when the website had edited the parent template, e.g.
        its header) gets that copy switched off. Idempotent: inactive copies
        are left alone, so a second run changes nothing. Returns the number
        of copies created or switched off.
        """
        View = self.env['ir.ui.view'].sudo().with_context(active_test=False)
        if websites is None:
            websites = self.sudo().search([])
        websites = websites.sudo().filtered(lambda w: not w._t4_is_taller4())
        views = self._t4_switched_off_views()
        created = 0
        for website in websites:
            for view in views:
                existing = View.search([
                    ('key', '=', view.key),
                    ('website_id', '=', website.id),
                ], limit=1)
                if existing:
                    if existing.active:
                        existing.with_context(no_cow=True).write({'active': False})
                        created += 1
                        _logger.info(
                            'web_taller4: switched off existing copy %s of view %s for website %s (%s)',
                            existing.id, view.key, website.id, website.name)
                    else:
                        _logger.info(
                            'web_taller4: view %s already off for website %s (%s), skipped',
                            view.key, website.id, website.name)
                    continue
                # Writing in a website context triggers the website COW: a
                # website-specific copy is created and receives the value.
                view.with_context(website_id=website.id).write({'active': False})
                created += 1
                _logger.info(
                    'web_taller4: switched off view %s for website %s (%s)',
                    view.key, website.id, website.name)
        return created
