import logging

from odoo import api, SUPERUSER_ID

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    """Los pedidos completados antes del aviso no deben aparecer como pendientes."""
    env = api.Environment(cr, SUPERUSER_ID, {'tracking_disable': True})
    websites = env['website'].search([]).filtered(lambda w: w._t4_is_taller4())
    orders = env['sale.order'].search([
        ('website_id', 'in', websites.ids), ('state', 'in', ['sent', 'sale', 'done'])])
    orders.write({
        't4_order_completed': True,
        't4_order_handled': True,
        't4_order_alert_sent': True,
    })
    # La plantilla anterior es noupdate: Odoo no la elimina por sí solo.
    old_template = env.ref('web_taller4.mail_template_t4_pickup_alert', raise_if_not_found=False)
    if old_template:
        old_template.unlink()
    env.flush_all()
    _logger.info('Taller4 order alerts upgrade: %s previous orders marked as handled', len(orders))
