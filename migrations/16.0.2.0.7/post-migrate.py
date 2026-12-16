import logging

from odoo import api, SUPERUSER_ID

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    for website in env['website'].search([]).filtered(lambda w: w._t4_is_taller4()):
        count = website._t4_reset_edited_views()
        website.homepage_url = '/taller4'
        _logger.info('Taller4 HTML reference upgrade: website %s, %s edited views backed up and reset',
                     website.id, count)
