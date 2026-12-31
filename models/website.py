import logging
import random
from urllib.parse import quote

from odoo import api, fields, models
from odoo.osv import expression
from odoo.tools.misc import hmac

from .product_template import t4_normalize

_logger = logging.getLogger(__name__)

TALLER4_WEBSITE_NAME = 'Taller4'

# Modules that are new on the target databases and whose frontend views must
# stay switched off on every non-Taller4 website (research.md R2).
T4_SWITCHED_OFF_MODULES = ('website_sale_wishlist',)

# Editor-only parents: not frontend markup, left untouched.
T4_EDITOR_TEMPLATES = ('website.snippet_options', 'website.snippets')

# Taller4 top menu (FR-003), in order: (label, url).
T4_TOP_MENU = (
    ('LO NUEVO', '/coleccion/nuevo'),
    ('CATEGORÍAS', '/shop'),
    ('MARCAS', '/marcas'),
    ('OFERTAS', '/shop?ofertas=1'),
    ('SÉ PARTE', '/se-parte'),
    ('CONTACTO', '/contacto#contact'),
)

# Prefix of the attachments holding backups of editor-edited view copies.
T4_BACKUP_PREFIX = 'web_taller4_backup_'

# Brand artwork shipped with the module (static/src/img/marcas), converted from
# Assets/Taller4Fotos/Marcas because the brand records have no logo image.
# Keys are file names; the values are the spellings seen in the folder names
# and in the database (research.md R15).
T4_BRAND_LOGO_FILES = {
    'amelia-gomez.webp': ('Amelia Gomez',),
    'chill-happens-x-muji.webp': ('Chill Happens', 'Chill Happens x Muji'),
    'cruz-y-cruz.webp': ('Cruz y Cruz',),
    'de-cleme.webp': ('De Cleme Zapatería',),
    'delfina-interiors.webp': ('Delfina Interiors',),
    'le-boise-essences.webp': ('Le Boisé', 'Le Boisé essences'),
    'mi-nena-lola-mnl.webp': ('Mi Nena Lola', 'Mi Nena Lola (MNL)'),
    'nowhere.webp': ('Nowhere',),
    'okkia.webp': ('Okkia',),
    'pasion-sevillana.webp': ('Pasión Sevillana',),
    'pure-body.webp': ('Pure Body',),
    'urke.webp': ('Urké',),
    'yotecielo.webp': ('Yo te Cielo',),
    'zibba.webp': ('Zibbā',),
    'zoco-di-mani.webp': ('Zoco di Mani',),
}


def t4_brand_key(name):
    """Brand name reduced to its letters and digits, uppercase: two spellings
    of the same brand ("ZOCODIMANI", "Zoco di Mani") share one key."""
    return ''.join(char for char in t4_normalize(name) if char.isalnum()).upper()


# Normalized brand name -> logo URL.
T4_BRAND_LOGOS = {
    t4_brand_key(alias): '/web_taller4/static/src/img/marcas/%s' % filename
    for filename, aliases in T4_BRAND_LOGO_FILES.items()
    for alias in aliases
}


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

    def _t4_is_brand_user(self):
        """Whether the current user manages an active brand: as its user, or
        as a contact of its associated company. With sudo: portal users
        cannot read ``method_minori.marcas``."""
        user = self.env.user
        if user._is_public():
            return False
        return bool(self.env['method_minori.marcas'].sudo().search_count([
            '|',
            ('user_id', '=', user.id),
            ('partner_id', 'child_of', user.partner_id.commercial_partner_id.id),
        ], limit=1))

    def _t4_can_use_sales_system(self):
        """Whether Mi cuenta offers the sales system: brands and
        administrators."""
        return self.env.user.has_group('base.group_system') or self._t4_is_brand_user()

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
        domain = [('active', '=', True), ('company_id', '=', self.company_id.id)]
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

    def _t4_brand_logo(self, brand):
        """Image URL of a brand tile: the brand's own ``marca_imagen`` when it
        has one, else the artwork shipped with the module, else False so the
        tile shows the brand name (research.md R15)."""
        self.ensure_one()
        if not self._t4_is_taller4():
            return False
        if brand.with_context(bin_size=True).marca_imagen:
            return '/t4/marca/%s/logo' % brand.id
        return T4_BRAND_LOGOS.get(t4_brand_key(brand.name), False)

    def _t4_new_arrivals(self, limit=4):
        """Latest published products of this website whose ribbon is of type
        ``nuevo`` (FR-012), for the Home "Lo nuevo" section. Searched with
        sudo (the ribbon type is not readable by everyone) and returned
        without sudo so prices and access follow the visitor."""
        self.ensure_one()
        domain = expression.AND([self.sale_product_domain(), [
            ('is_published', '=', True),
            ('website_ribbon_id.tipo', '=', 'nuevo'),
        ]])
        return self.env['product.template'].sudo().search(
            domain, order='create_date desc, id desc', limit=limit).sudo(False)

    def _t4_reference_products(self, limit=4):
        """Prefer marked arrivals, then the latest real published products."""
        self.ensure_one()
        products = self._t4_new_arrivals(limit=limit)
        if products:
            return products
        return self.env['product.template'].sudo().search(
            self.sale_product_domain() + [('is_published', '=', True)],
            order='create_date desc, id desc', limit=limit).sudo(False)

    def _t4_reference_categories(self):
        """Editorial images from the supplied HTML, native catalog URLs."""
        self.ensure_one()
        if not self._t4_is_taller4():
            return []
        from odoo.addons.http_routing.models.ir_http import slug
        categories = self.env['product.public.category'].sudo().search(
            self.website_domain() + [('parent_id', '=', False)])
        items = []
        for name, key, aliases in (
            ('Mujer', 'mujer', ('mujer',)),
            ('Hombre', 'hombre', ('hombre',)),
            ('Deco', 'deco', ('deco', 'casa')),
            ('Accesorios', 'accesorios', ('accesorios', 'joyas')),
            ('Beauty', 'beauty', ('beauty', 'belleza')),
            ('Regalos', 'regalos', ('regalos',)),
        ):
            category = categories.filtered(lambda c: c.name.casefold() in aliases)[:1]
            items.append({
                'name': name,
                'image': '/web_taller4/static/src/img/reference/%s.webp' % key,
                'url': '/shop/category/%s' % slug(category) if category
                       else '/shop?search=%s' % quote(name),
            })
        return items

    def _t4_contact_form_signature(self):
        """Sign only the website's configured recipient for native forms."""
        self.ensure_one()
        return hmac(self.sudo().env, 'website_form_signature', self.t4_contact_email or '')

    @api.model
    def _t4_product_category_label(self, product):
        """"PARENT · CHILD" label of the product's first public category,
        or an empty string (no placeholder text, FR-036)."""
        category = product.public_categ_ids[:1]
        if not category:
            return ''
        names = [category.parent_id.name, category.name] if category.parent_id else [category.name]
        return ' · '.join(names)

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
        if path.startswith('/contacto'):
            return 'contacto'
        if path.startswith('/shop'):
            if ofertas:
                return 'ofertas'
            return 'categorias'
        return ''

    # ------------------------------------------------------------------
    # 16.0.2.0.1 post-migration (T040, research.md R12). Each step is
    # idempotent and logged; the migration script only calls
    # ``_t4_upgrade_home``.
    # ------------------------------------------------------------------

    @api.model
    def _t4_upgrade_home(self):
        """Run the Home upgrade steps on the Taller4 website. Returns what
        changed: ``{'views_reset': int, 'menu_rebuilt': bool,
        'cookies_bar_set': bool}``."""
        result = {'views_reset': 0, 'menu_rebuilt': False, 'cookies_bar_set': False}
        taller4 = self.sudo().search([]).filtered(lambda w: w._t4_is_taller4())
        if not taller4:
            _logger.warning('web_taller4: no Taller4 website, Home upgrade skipped')
            return result
        for website in taller4:
            # Views first: deleting an edited page copy also deletes the menus
            # that pointed at its page copy, and the menu step rebuilds them.
            result['views_reset'] += website._t4_reset_edited_views()
            result['menu_rebuilt'] |= website._t4_rebuild_top_menu()
            if not website.cookies_bar:
                website.cookies_bar = True
                result['cookies_bar_set'] = True
                _logger.info('web_taller4: cookie bar switched on for website %s', website.id)
            else:
                _logger.info('web_taller4: cookie bar already on for website %s, skipped', website.id)
        return result

    def _t4_reset_edited_views(self):
        """Back up into an ``ir.attachment`` the arch of every
        website-specific copy of a ``web_taller4.*`` view of this website
        (copies made by the website editor), then delete those copies so the
        module design shows again. Copies of other websites are untouched.
        Returns the number of copies deleted."""
        self.ensure_one()
        View = self.env['ir.ui.view'].sudo().with_context(active_test=False)
        Attachment = self.env['ir.attachment'].sudo()
        copies = View.search([
            ('website_id', '=', self.id),
            ('key', '=like', 'web_taller4.%'),
        ], order='id')
        if not copies:
            _logger.info('web_taller4: no edited web_taller4 view copies on website %s', self.id)
            return 0
        for copy in copies:
            name = '%s%s_w%s_v%s.xml' % (T4_BACKUP_PREFIX, copy.key, self.id, copy.id)
            if not Attachment.search_count([('name', '=', name), ('res_model', '=', 'website')]):
                Attachment.create({
                    'name': name,
                    'res_model': 'website',
                    'res_id': self.id,
                    'mimetype': 'application/xml',
                    'raw': (copy.arch_db or '').encode(),
                    'description': 'Backup of the editor-edited copy %s (view %s, website %s) '
                                   'made by the web_taller4 16.0.2.0.1 upgrade.' % (copy.key, copy.id, self.id),
                })
            _logger.info('web_taller4: backed up view copy %s (%s) of website %s as %s',
                         copy.id, copy.key, self.id, name)
        count = len(copies)
        copies.with_context(no_cow=True).unlink()
        _logger.info('web_taller4: deleted %s edited view copies of website %s', count, self.id)
        return count

    def _t4_rebuild_top_menu(self):
        """Make the children of this website's main menu exactly
        ``T4_TOP_MENU``. Other websites' menus are never touched. Returns
        True when the menu was rebuilt, False when it already matched."""
        self.ensure_one()
        Menu = self.env['website.menu'].sudo()
        root = self.menu_id
        if not root:
            _logger.warning('web_taller4: website %s has no main menu, menu step skipped', self.id)
            return False
        current = root.child_id.sorted(lambda m: (m.sequence, m.id))
        if [(m.name, m.url) for m in current] == list(T4_TOP_MENU) and not current.child_id:
            _logger.info('web_taller4: top menu of website %s already up to date, skipped', self.id)
            return False
        _logger.info('web_taller4: replacing top menu entries %s of website %s',
                     [(m.name, m.url) for m in current], self.id)
        current.unlink()
        for sequence, (label, url) in enumerate(T4_TOP_MENU, start=1):
            Menu.create({
                'name': label,
                'url': url,
                'parent_id': root.id,
                'website_id': self.id,
                'sequence': sequence * 10,
            })
        _logger.info('web_taller4: top menu of website %s rebuilt with %s', self.id,
                     [label for label, _url in T4_TOP_MENU])
        return True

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
