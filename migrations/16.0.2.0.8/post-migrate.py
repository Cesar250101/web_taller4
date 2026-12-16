import logging

from odoo import api, SUPERUSER_ID

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    """Brand tiles now show the artwork shipped with the module, so an
    editor-edited copy of the brand views would hide the new logos."""
    env = api.Environment(cr, SUPERUSER_ID, {})
    for website in env['website'].search([]).filtered(lambda w: w._t4_is_taller4()):
        count = website._t4_reset_edited_views()
        _logger.info('Taller4 brand logos upgrade: website %s, %s edited views backed up and reset',
                     website.id, count)
