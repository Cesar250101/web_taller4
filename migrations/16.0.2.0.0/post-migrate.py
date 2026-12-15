"""web_taller4 16.0.2.0.0 post-migration.

Steps (each one logged, each one idempotent):
1. Locate the Taller4 website.
2. Switch off the frontend views of the newly installed website_sale_wishlist
   dependency on every website other than Taller4 (research.md R2, T040a).

Later tasks (T040, T054, T080) add their own steps here.
"""
import logging

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    Website = env['website']

    _logger.info('web_taller4 16.0.2.0.0: post-migration from %s started', version)

    taller4 = Website.search([('name', '=', 'Taller4')], limit=1)
    if taller4:
        _logger.info('web_taller4 16.0.2.0.0: Taller4 website found (id %s)', taller4.id)
    else:
        _logger.warning('web_taller4 16.0.2.0.0: no website named Taller4; Taller4-only steps skipped')

    others = Website.search([]).filtered(lambda w: not w._t4_is_taller4())
    _logger.info('web_taller4 16.0.2.0.0: switching off wishlist views on websites %s',
                 [(w.id, w.name) for w in others])
    created = Website._t4_disable_wishlist_on_other_websites(others)
    _logger.info('web_taller4 16.0.2.0.0: %s website-specific view copies created or switched off', created)

    _logger.info('web_taller4 16.0.2.0.0: post-migration finished')
