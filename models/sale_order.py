from odoo import fields, models


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    t4_terms_accepted_at = fields.Datetime(
        string='Aceptó términos el (Taller4)',
        copy=False,
        help='Fecha en que el cliente aceptó los Términos en el checkout de Taller4.',
    )
