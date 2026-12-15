import logging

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
