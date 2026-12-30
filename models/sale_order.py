from odoo import fields, models


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    t4_terms_accepted_at = fields.Datetime(
        string='Aceptó términos el (Taller4)',
        copy=False,
        help='Fecha en que el cliente aceptó los Términos en el checkout de Taller4.',
    )
    t4_delivery_method = fields.Selection(
        [('shipping', 'Envío'), ('pickup', 'Retiro en tienda')],
        string='Entrega (Taller4)',
        copy=False,
    )
    t4_is_gift = fields.Boolean(
        string='Es para regalo',
        copy=False,
        help='El cliente pidió envoltorio de regalo y ticket de cambio.',
    )
