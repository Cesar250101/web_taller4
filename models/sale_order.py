import logging

from odoo import api, fields, models

_logger = logging.getLogger(__name__)

# Retiros confirmados que el equipo de tienda todavía no atiende.
T4_PICKUP_PENDING_DOMAIN = [
    ('t4_delivery_method', '=', 'pickup'),
    ('t4_pickup_handled', '=', False),
    ('state', 'in', ['sale', 'done']),
]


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
    t4_pickup_handled = fields.Boolean(
        string='Retiro atendido',
        copy=False,
        readonly=True,
        tracking=True,
    )
    t4_pickup_alert_sent = fields.Boolean(
        string='Aviso de retiro enviado',
        copy=False,
        readonly=True,
    )

    def action_confirm(self):
        result = super().action_confirm()
        for order in self:
            order._t4_queue_pickup_alert()
        return result

    def _t4_queue_pickup_alert(self):
        """Encola el aviso al equipo de tienda, una sola vez por pedido.

        Ningún problema de este aviso puede impedir la confirmación.
        """
        self.ensure_one()
        if self.t4_delivery_method != 'pickup' or self.t4_pickup_alert_sent \
                or self.state not in ('sale', 'done'):
            return
        try:
            with self.env.cr.savepoint():
                order = self.sudo()
                team = self.env.ref('web_taller4.group_t4_store_team').sudo()
                # Solo quienes pueden abrir pedidos de la compañía del pedido.
                partners = team.users.filtered(
                    lambda user: order.company_id in user.company_ids and user.email
                ).partner_id
                if not partners:
                    _logger.warning(
                        'Pedido %s con retiro en tienda: el equipo de tienda no tiene '
                        'usuarios con correo en su compañía; no se envía el aviso.', order.name)
                    return
                template = self.env.ref('web_taller4.mail_template_t4_pickup_alert').sudo()
                template.send_mail(order.id, email_values={
                    'recipient_ids': [(6, 0, partners.ids)],
                })
                order.t4_pickup_alert_sent = True
                # La cola corre cada hora: se adelanta para que el aviso salga pronto.
                self.env.ref('mail.ir_cron_mail_scheduler_action').sudo()._trigger()
        except Exception:
            _logger.exception(
                'No se pudo encolar el aviso de retiro del pedido %s.', self.id)

    def _t4_backend_url(self):
        self.ensure_one()
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        return '%s/web#id=%s&model=sale.order&view_type=form' % (base_url, self.id)

    def action_t4_mark_pickup_handled(self):
        self.write({'t4_pickup_handled': True})
        return True

    @api.model
    def t4_pickup_pending_count(self):
        """Retiros pendientes que ve el usuario; False si no es del equipo."""
        if not self.env.user.has_group('web_taller4.group_t4_store_team'):
            return False
        return self.search_count(T4_PICKUP_PENDING_DOMAIN)
