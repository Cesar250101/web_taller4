from odoo import fields, models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    t4_first_name = fields.Char(string='Nombre (Taller4)')
    t4_last_name = fields.Char(string='Apellido (Taller4)')
    t4_circulo_member = fields.Boolean(string='Miembro Círculo Taller 4')
    t4_terms_accepted_at = fields.Datetime(
        string='Aceptó términos el',
        help='Fecha en que aceptó los Términos y la Política de privacidad.',
    )
    t4_marketing_optin = fields.Boolean(
        string='Acepta novedades',
        help='Consiente recibir novedades por correo o WhatsApp.',
    )
    t4_marketing_optin_at = fields.Datetime(
        string='Fecha consentimiento novedades',
        help='Fecha del último cambio del consentimiento de novedades.',
    )

    t4_is_pickup = fields.Boolean(string='Retiro en tienda (Taller4)', copy=False)

    def _t4_set_marketing_optin(self, value):
        """Set the marketing consent and stamp the date of the change."""
        self.write({
            't4_marketing_optin': bool(value),
            't4_marketing_optin_at': fields.Datetime.now(),
        })
