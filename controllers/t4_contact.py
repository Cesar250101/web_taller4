import logging

from odoo.http import request
from odoo.tools import plaintext2html

from odoo.addons.website.controllers.form import WebsiteForm

_logger = logging.getLogger(__name__)


class T4ContactForm(WebsiteForm):
    """The "Escríbenos" form keeps emailing the Taller4 contact address and
    also opens a CRM lead, flagged by its hidden ``t4_create_lead`` field.

    The hooks are ``extract_data`` and ``insert_record`` because other addons
    replace ``_handle_website_form`` without calling ``super``."""

    def extract_data(self, model, values):
        # Keeps the flag out of the email body.
        values = {key: value for key, value in values.items() if key != 't4_create_lead'}
        return super().extract_data(model, values)

    def insert_record(self, request, model, values, custom, meta=None):
        record_id = super().insert_record(request, model, values, custom, meta=meta)
        # A wrong recipient signature aborts the request afterwards, which
        # rolls the lead back together with the email.
        if (request.params.get('t4_create_lead') and model.sudo().model == 'mail.mail'
                and request.website._t4_is_taller4()):
            # A CRM failure must not cost the visitor's message.
            try:
                with request.env.cr.savepoint():
                    self._t4_create_contact_lead(request.params)
            except Exception:
                _logger.exception('web_taller4: contact email queued but the CRM lead failed')
        return record_id

    def _t4_create_contact_lead(self, values):
        request.env['crm.lead'].sudo().with_context(mail_create_nosubscribe=True).create({
            'name': values.get('subject') or 'Contacto desde el sitio web',
            'contact_name': values.get('contact_name'),
            'email_from': values.get('email_from'),
            'phone': values.get('phone'),
            'description': plaintext2html(values.get('description') or ''),
            'company_id': request.website.company_id.id,
        })
