import re
from unittest.mock import patch

from odoo import api
from odoo.tests import tagged

from .common import T4HttpCase


@tagged('post_install', '-at_install')
class TestContactForm(T4HttpCase):
    """The "Escríbenos" form emails the Taller4 contact address and opens a
    CRM lead; the other mail forms of the site only send the email."""

    def setUp(self):
        super().setUp()
        self.website_other.domain = False
        self.website_taller4.domain = self.base_url()
        self.website_taller4.t4_contact_email = 'contacto@taller4.cl'

    def _submit(self, url, **values):
        page = self.url_open(url).text
        token = re.search(r'name="csrf_token" value="([^"]+)"', page).group(1)
        signature = re.search(r'name="website_form_signature" value="([^"]+)"', page).group(1)
        data = {
            'csrf_token': token,
            'website_form_signature': signature,
            'email_to': 'contacto@taller4.cl',
            'contact_name': 'Ana Prueba',
            'email_from': 'ana@example.com',
            'phone': '+56 9 1111 1111',
            'subject': 'T4 contact test',
            'description': 'Quiero hacer una consulta',
        }
        data.update(values)
        response = self.url_open('/website/form/mail.mail', data=data)
        self.assertIn('id', response.json())

    def _leads(self):
        return self.env['crm.lead'].search([('email_from', '=', 'ana@example.com')])

    def test_contact_form_creates_a_lead(self):
        # base_localizacion_clientes overrides crm.lead.create with a stage
        # lookup that needs crm_stage_multi_company; skip that override here.
        lead_classes = [cls for cls in type(self.env['crm.lead']).__mro__
                        if cls.__module__.startswith('odoo.addons.base_localizacion_clientes.')
                        and 'create' in vars(cls)]

        def skip_override(cls):
            @api.model_create_multi
            def create(model, vals_list):
                return super(cls, model).create(vals_list)
            return create

        for cls in lead_classes:
            patcher = patch.object(cls, 'create', skip_override(cls))
            patcher.start()
            self.addCleanup(patcher.stop)

        self._submit('/contacto', t4_create_lead='1')
        lead = self._leads()
        self.assertEqual(len(lead), 1)
        self.assertEqual(lead.name, 'T4 contact test')
        self.assertEqual(lead.contact_name, 'Ana Prueba')
        self.assertEqual(lead.phone, '+56 9 1111 1111')
        self.assertIn('Quiero hacer una consulta', lead.description)
        self.assertEqual(lead.company_id, self.website_taller4.company_id)

    def test_lead_failure_still_accepts_the_message(self):
        controller = 'odoo.addons.web_taller4.controllers.t4_contact'
        with patch(controller + '.T4ContactForm._t4_create_contact_lead',
                   side_effect=ValueError('CRM down')), \
                self.assertLogs(controller, level='ERROR'):
            self._submit('/contacto', t4_create_lead='1')

    def test_contact_page_asks_for_a_lead(self):
        self.assertIn('name="t4_create_lead"', self.url_open('/contacto').text)

    def test_other_taller4_forms_create_no_lead(self):
        self._submit('/se-parte')
        self.assertFalse(self._leads())
