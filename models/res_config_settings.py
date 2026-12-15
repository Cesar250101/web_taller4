from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    t4_community_url = fields.Char(
        related='website_id.t4_community_url',
        readonly=False,
    )
    t4_contact_email = fields.Char(
        related='website_id.t4_contact_email',
        readonly=False,
    )
