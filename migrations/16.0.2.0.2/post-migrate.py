"""web_taller4 16.0.2.0.2 post-migration (T054, US2).

Steps (logic in ``product.template._t4_upgrade_listing``; idempotent, logged):
1. Taller4 ``shop_ppg = 12`` (FR-017). Other websites are not touched.
2. Fill ``t4_search_text`` for any template still without it (Odoo computes
   the new stored field on upgrade; this only covers gaps).
3. Compute ``t4_sales_qty`` once, so "Más vendido" works before the first
   daily cron run.
The header search already has autocomplete on (native defaults), so no
website option needs to change.
"""
import logging

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    _logger.info('web_taller4 16.0.2.0.2: post-migration from %s started', version)
    result = env['product.template']._t4_upgrade_listing()
    _logger.info('web_taller4 16.0.2.0.2: post-migration finished: %s', result)
