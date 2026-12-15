"""web_taller4 16.0.2.0.1 post-migration (T040, research.md R12).

Steps (logic in ``website._t4_upgrade_home``; each step logged and idempotent):
1. Back up into an ``ir.attachment`` every website-specific copy of a
   ``web_taller4.*`` view of the Taller4 website (copies saved by the website
   editor), then delete those copies so the new Home design shows.
2. Rebuild the Taller4 top menu: LO NUEVO, CATEGORÍAS, MARCAS, OFERTAS,
   SÉ PARTE. Other websites' menus are not touched.
3. Switch on the Taller4 cookie bar.
"""
import logging

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    _logger.info('web_taller4 16.0.2.0.1: post-migration from %s started', version)
    result = env['website']._t4_upgrade_home()
    _logger.info('web_taller4 16.0.2.0.1: post-migration finished: %s', result)
