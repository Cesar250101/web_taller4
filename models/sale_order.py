import logging

from odoo import api, fields, models
from odoo.exceptions import AccessError

_logger = logging.getLogger(__name__)

# Estados de un pedido web que ya pasó por el checkout.
T4_COMPLETED_STATES = ('sent', 'sale', 'done')
# Pedidos completados que el equipo de tienda todavía no atiende.
T4_PENDING_DOMAIN = [
    ('t4_order_completed', '=', True),
    ('t4_order_handled', '=', False),
    ('state', 'in', list(T4_COMPLETED_STATES)),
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
    t4_delivery_label = fields.Char(string='Entrega', compute='_compute_t4_delivery_label')
    t4_order_completed = fields.Boolean(
        string='Checkout completado (Taller4)',
        copy=False,
        readonly=True,
        help='El cliente terminó la compra en el sitio web Taller4.',
    )
    t4_order_handled = fields.Boolean(
        string='Pedido atendido',
        copy=False,
        readonly=True,
        tracking=True,
    )
    t4_order_alert_sent = fields.Boolean(
        string='Aviso de pedido enviado',
        copy=False,
        readonly=True,
    )
    t4_can_handle_order = fields.Boolean(compute='_compute_t4_can_handle_order')

    @api.depends_context('uid')
    def _compute_t4_can_handle_order(self):
        self.t4_can_handle_order = self.env.user in self.env['crm.team']._t4_order_alert_users()

    @api.depends('t4_delivery_method')
    def _compute_t4_delivery_label(self):
        for order in self:
            # Sin método elegido, el checkout despacha al cliente.
            order.t4_delivery_label = 'Retiro en tienda' \
                if order.t4_delivery_method == 'pickup' else 'Envío'

    def action_quotation_sent(self):
        result = super().action_quotation_sent()
        self._t4_register_completed_orders()
        return result

    def action_confirm(self):
        result = super().action_confirm()
        self._t4_register_completed_orders()
        return result

    def _t4_register_completed_orders(self):
        """Marca los pedidos web de Taller4 que terminaron el checkout y avisa.

        Ningún problema de este registro puede interrumpir la compra.
        """
        for order in self.sudo():
            try:
                with self.env.cr.savepoint():
                    if order.state not in T4_COMPLETED_STATES or not order.website_id \
                            or not order.website_id._t4_is_taller4():
                        continue
                    order.t4_order_completed = True
            except Exception:
                _logger.exception('No se pudo registrar el pedido web %s.', order.id)
                continue
            order._t4_queue_order_alert()

    def _t4_queue_order_alert(self):
        """Encola el aviso a los equipos marcados, una sola vez por pedido."""
        self.ensure_one()
        if self.t4_order_alert_sent:
            return
        try:
            with self.env.cr.savepoint():
                order = self.sudo()
                # Solo quienes pueden abrir pedidos de la compañía del pedido.
                partners = self.env['crm.team']._t4_order_alert_users().filtered(
                    lambda user: order.company_id in user.company_ids and user.email
                ).partner_id
                if not partners:
                    _logger.warning(
                        'Pedido web %s: ningún equipo de ventas con "Notificar nuevos '
                        'pedidos por correo" tiene miembros o responsable con correo en su '
                        'compañía; no se envía el aviso.', order.name)
                    return
                template = self.env.ref('web_taller4.mail_template_t4_order_alert').sudo()
                template.send_mail(order.id, email_values={
                    'recipient_ids': [(6, 0, partners.ids)],
                })
                order.t4_order_alert_sent = True
                # La cola corre cada hora: se adelanta para que el aviso salga pronto.
                self.env.ref('mail.ir_cron_mail_scheduler_action').sudo()._trigger()
        except Exception:
            _logger.exception('No se pudo encolar el aviso del pedido %s.', self.id)

    def _t4_state_label(self):
        self.ensure_one()
        return 'Pago pendiente' if self.state == 'sent' else 'Confirmado'

    def _t4_backend_url(self):
        self.ensure_one()
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        return '%s/web#id=%s&model=sale.order&view_type=form' % (base_url, self.id)

    def action_t4_mark_order_handled(self):
        if not self.env.su and self.env.user not in self.env['crm.team']._t4_order_alert_users():
            raise AccessError(
                'Solo los miembros o responsables de un equipo de ventas que recibe los '
                'pedidos pueden marcarlos como atendidos.')
        self.write({'t4_order_handled': True})
        return True

    @api.model
    def t4_pending_order_count(self):
        """Pedidos pendientes que ve el usuario; False si no le corresponde el aviso."""
        if self.env.user not in self.env['crm.team']._t4_order_alert_users() \
                or not self.check_access_rights('read', raise_exception=False):
            return False
        return self.search_count(T4_PENDING_DOMAIN)


class PaymentTransaction(models.Model):
    _inherit = 'payment.transaction'

    def _set_pending(self, state_message=None):
        txs = super()._set_pending(state_message=state_message)
        # Un pedido que ya estaba en "enviado" no pasa por action_quotation_sent.
        txs.sale_order_ids._t4_register_completed_orders()
        return txs
