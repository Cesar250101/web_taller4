from odoo import api, fields, models


class CrmTeam(models.Model):
    _inherit = 'crm.team'

    t4_notify_orders = fields.Boolean(
        string='Notificar nuevos pedidos por correo',
        help='Los miembros y el responsable de este equipo reciben un correo por cada '
             'pedido web de Taller4, ven el botón "Pedidos" en la barra superior y pueden '
             'marcar los pedidos como atendidos.',
    )

    @api.model
    def _t4_order_alert_users(self):
        """Miembros y responsables activos de los equipos con el aviso marcado."""
        teams = self.sudo().search([('t4_notify_orders', '=', True), ('active', '=', True)])
        return (teams.member_ids | teams.user_id).filtered('active')
