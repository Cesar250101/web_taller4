"""Initialize legacy NULL sales quantities before descending shop sorting."""
import logging

from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    result = env['product.template']._t4_upgrade_listing()
    logging.getLogger(__name__).info(
        'web_taller4 16.0.2.0.3: listing upgrade from %s: %s', version, result)
