import runpy
from unittest.mock import patch

from odoo.exceptions import AccessError
from odoo.modules.module import get_module_resource
from odoo.tests import tagged
from odoo.tests.common import TransactionCase
from odoo.tools.safe_eval import safe_eval


@tagged('post_install', '-at_install')
class TestOrderAlert(TransactionCase):
    """Aviso al equipo de tienda por cada pedido web completado en Taller4."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Website = cls.env['website']
        cls.website_taller4 = Website.search([('name', '=', 'Taller4')], limit=1) \
            or Website.create({'name': 'Taller4'})
        cls.website_other = Website.create({'name': 'T4 Other Site'})
        cls.company = cls.website_taller4.company_id
        salesman = 'sales_team.group_sale_salesman_all_leads'
        # Solo los equipos de la prueba quedan marcados.
        cls.env['crm.team'].search([]).write({'t4_notify_orders': False})
        cls.store_user = cls._user('t4_store_member', salesman)
        cls.leader = cls._user('t4_store_leader', salesman)
        cls.second_member = cls._user('t4_second_member', salesman)
        cls.other_user = cls._user('t4_outsider', salesman)
        cls.team = cls._team('T4 Tienda', True, cls.leader, cls.store_user)
        # El responsable de este equipo ya es miembro del anterior.
        cls.second_team = cls._team('T4 Bodega', True, cls.store_user, cls.second_member)
        cls.unchecked_team = cls._team('T4 Sin aviso', False, None, cls.other_user)
        cls.customer = cls.env['res.partner'].create({
            'name': 'T4 Cliente <script>alert(1)</script>',
            'phone': '+56 9 2222 2222',
            'email': 'customer@example.com',
        })
        cls.product = cls.env['product.product'].create({
            'name': 'T4 Alert Product <b>x</b>', 'type': 'consu', 'list_price': 1000,
        })

    @classmethod
    def _user(cls, login, group=None, **values):
        groups = [cls.env.ref('base.group_user').id]
        if group:
            groups.append(cls.env.ref(group).id)
        return cls.env['res.users'].with_context(no_reset_password=True).create(dict({
            'name': login, 'login': login, 'email': '%s@example.com' % login,
            'company_id': cls.company.id, 'company_ids': [(6, 0, cls.company.ids)],
            'groups_id': [(6, 0, groups)],
        }, **values))

    @classmethod
    def _team(cls, name, notify, leader, members):
        return cls.env['crm.team'].create({
            'name': name, 'company_id': False, 't4_notify_orders': notify,
            'user_id': leader.id if leader else False,
            'member_ids': [(6, 0, members.ids)],
        })

    def _order(self, method='shipping', website=None):
        """Carrito en borrador; ``website=False`` es un pedido sin sitio web."""
        if website is None:
            website = self.website_taller4
        return self.env['sale.order'].create({
            'partner_id': self.customer.id,
            'company_id': self.website_taller4.company_id.id,
            'website_id': website.id if website else False,
            't4_delivery_method': method,
            'order_line': [(0, 0, {'product_id': self.product.id, 'product_uom_qty': 3})],
        })

    def _transaction(self, order):
        return self.env['payment.transaction'].create({
            'provider_id': self.env.ref('payment.payment_provider_transfer').id,
            'reference': 'T4-TEST-%s' % order.id,
            'amount': order.amount_total,
            'currency_id': order.currency_id.id,
            'partner_id': order.partner_id.id,
            'sale_order_ids': [(6, 0, order.ids)],
        })

    def _mails(self, order):
        return self.env['mail.mail'].sudo().search([
            ('model', '=', 'sale.order'), ('res_id', '=', order.id),
            ('subject', '=', 'Nuevo pedido web: %s' % order.name),
        ])

    def _pending(self):
        action = self.env.ref('web_taller4.action_t4_orders_pending')
        return self.env['sale.order'].search(safe_eval(action.domain))

    def _count(self, user=None):
        return self.env['sale.order'].with_user(user or self.store_user).t4_pending_order_count()

    def _recipients(self):
        order = self._order()
        order.action_confirm()
        return self._mails(order).recipient_ids

    def test_recipients_are_members_and_leaders_of_checked_teams(self):
        expected = (self.store_user | self.leader | self.second_member).partner_id
        order = self._order()
        # El equipo asignado al pedido no limita los destinatarios.
        order.team_id = self.unchecked_team
        order.action_confirm()
        recipients = self._mails(order).recipient_ids
        self.assertEqual(recipients.sorted('id'), expected.sorted('id'))

    def test_recipients_need_email_active_user_and_order_company(self):
        Company = self.env['res.company']
        other_company = Company.search([('id', '!=', self.company.id)], limit=1) \
            or Company.create({'name': 'T4 Otra compañía'})
        self.leader.partner_id.email = False
        self.second_member.write({
            'company_id': other_company.id, 'company_ids': [(6, 0, other_company.ids)]})
        self.assertEqual(self._recipients(), self.store_user.partner_id)

    def test_archived_user_and_archived_team_are_excluded(self):
        self.second_team.active = False
        self.leader.active = False
        self.assertEqual(self._recipients(), self.store_user.partner_id)

    def test_no_checked_team_logs_warning_and_stays_pending(self):
        (self.team | self.second_team).t4_notify_orders = False
        order = self._order()
        with self.assertLogs('odoo.addons.web_taller4.models.sale_order', 'WARNING'):
            order.action_confirm()
        self.assertIn(order.state, ('sale', 'done'))
        self.assertIn(order, self._pending())
        self.assertFalse(self._mails(order))

    def test_replaced_group_is_gone(self):
        self.assertFalse(self.env.ref(
            'web_taller4.group_t4_store_team', raise_if_not_found=False))

    def test_team_views_show_the_check(self):
        for view_type in ('form', 'tree'):
            arch = self.env['crm.team'].get_view(view_type=view_type)['arch']
            self.assertIn('t4_notify_orders', arch)

    def test_only_sales_managers_edit_the_check(self):
        manager = self._user('t4_sales_manager', 'sales_team.group_sale_manager')
        self.team.with_user(manager).t4_notify_orders = False
        self.assertFalse(self.team.t4_notify_orders)
        with self.assertRaises(AccessError):
            self.team.with_user(self.other_user).t4_notify_orders = True

    def test_draft_cart_has_no_alert(self):
        order = self._order()
        self.assertFalse(self._mails(order))
        self.assertNotIn(order, self._pending())

    def test_every_delivery_method_queues_one_email(self):
        for method, label in (('shipping', 'Envío'), ('pickup', 'Retiro en tienda'),
                              (False, 'Envío')):
            order = self._order(method)
            order.action_confirm()
            mail = self._mails(order)
            self.assertEqual(len(mail), 1)
            self.assertEqual(mail.state, 'outgoing')
            self.assertIn(self.store_user.partner_id, mail.recipient_ids)
            self.assertIn(order.name, mail.subject)
            body = str(mail.body_html)
            for expected in (order.name, label, 'Confirmado', 'T4 Cliente', '+56 9 2222 2222',
                             'T4 Alert Product',
                             '/web#id=%s&amp;model=sale.order&amp;view_type=form' % order.id):
                self.assertIn(expected, body)
            self.assertEqual(order.t4_delivery_label, label)
            self.assertIn(order, self._pending())

    def test_transfer_pending_then_paid_queues_exactly_one(self):
        order = self._order()
        tx = self._transaction(order)
        tx._set_pending()
        self.assertEqual(order.state, 'sent')
        mail = self._mails(order)
        self.assertEqual(len(mail), 1)
        self.assertIn('Pago pendiente', str(mail.body_html))
        self.assertIn(order, self._pending())
        tx._set_done()
        # Lo que hace el post-proceso del pago antes de conciliar.
        tx._check_amount_and_confirm_order()
        self.assertIn(order.state, ('sale', 'done'))
        self.assertEqual(len(self._mails(order)), 1)
        self.assertIn(order, self._pending())

    def test_transfer_on_an_order_already_sent_by_email(self):
        order = self._order()
        order.with_context(mark_so_as_sent=True).message_post(body='Cotización')
        self._transaction(order)._set_pending()
        self.assertEqual(len(self._mails(order)), 1)
        self.assertIn(order, self._pending())

    def test_quotation_emailed_from_backend_is_not_completed(self):
        order = self._order()
        order.with_context(mark_so_as_sent=True).message_post(body='Cotización')
        self.assertEqual(order.state, 'sent')
        self.assertFalse(self._mails(order))
        self.assertNotIn(order, self._pending())

    def test_other_or_no_website_has_no_alert(self):
        for website in (self.website_other, False):
            confirmed = self._order(website=website)
            confirmed.action_confirm()
            sent = self._order(website=website)
            self._transaction(sent)._set_pending()
            for order in (confirmed, sent):
                self.assertFalse(self._mails(order))
                self.assertNotIn(order, self._pending())

    def test_checkout_confirmation_as_public_user_queues_email(self):
        # El pago en línea confirma con sudo() sobre el usuario público.
        order = self._order()
        order.with_user(self.env.ref('base.public_user')).sudo().action_confirm()
        self.assertEqual(len(self._mails(order)), 1)

    def test_email_escapes_customer_data(self):
        order = self._order()
        order.action_confirm()
        body = str(self._mails(order).body_html)
        self.assertNotIn('<script>', body)
        self.assertNotIn('<b>x</b>', body)
        self.assertIn('&lt;script&gt;', body)

    def test_confirming_again_queues_no_second_email(self):
        order = self._order()
        order.action_confirm()
        order.write({'state': 'draft'})
        order.action_confirm()
        self.assertEqual(len(self._mails(order)), 1)

    def test_mail_failure_does_not_block_checkout(self):
        confirmed = self._order()
        sent = self._order()
        tx = self._transaction(sent)
        with patch.object(type(self.env['mail.template']), 'send_mail',
                          side_effect=ValueError('boom')), \
                self.assertLogs('odoo.addons.web_taller4.models.sale_order', 'ERROR'):
            confirmed.action_confirm()
            # El correo estándar al cliente también usa plantillas: se omite aquí.
            with patch.object(type(sent), '_send_order_confirmation_mail'):
                tx._set_pending()
        self.assertIn(confirmed.state, ('sale', 'done'))
        self.assertEqual(sent.state, 'sent')
        self.assertIn(confirmed, self._pending())
        self.assertIn(sent, self._pending())

    def test_count_and_mark_as_handled(self):
        before = self._count()
        order = self._order()
        self.assertEqual(self._count(), before, 'Un carrito no cuenta')
        order.action_confirm()
        self.assertEqual(self._count(), before + 1)
        order.with_user(self.store_user).action_t4_mark_order_handled()
        self.assertTrue(order.t4_order_handled)
        self.assertEqual(self._count(), before)
        self.assertNotIn(order, self._pending())

    def test_cancelled_order_is_not_pending(self):
        order = self._order()
        order.action_confirm()
        order._action_cancel()
        self.assertNotIn(order, self._pending())

    def test_count_is_for_members_and_leaders_of_checked_teams(self):
        self._order().action_confirm()
        for user in (self.store_user, self.leader, self.second_member):
            self.assertGreaterEqual(self._count(user), 1)
        self.assertIs(self._count(self.other_user), False)

    def test_count_is_false_for_a_member_without_sales_access(self):
        clerk = self._user('t4_clerk')
        self.unchecked_team.write({'t4_notify_orders': True, 'member_ids': [(4, clerk.id)]})
        self.assertIs(self._count(clerk), False)

    def test_only_members_or_leaders_mark_as_handled(self):
        order = self._order()
        order.action_confirm()
        self.assertFalse(order.with_user(self.other_user).t4_can_handle_order)
        with self.assertRaises(AccessError):
            order.with_user(self.other_user).action_t4_mark_order_handled()
        self.assertFalse(order.t4_order_handled)
        self.assertTrue(order.with_user(self.leader).t4_can_handle_order)
        order.with_user(self.leader).action_t4_mark_order_handled()
        self.assertTrue(order.t4_order_handled)

    def test_count_respects_record_rules(self):
        order = self._order()
        order.action_confirm()
        before = self._count()
        self.env['ir.rule'].create({
            'name': 'T4 test rule',
            'model_id': self.env['ir.model']._get_id('sale.order'),
            'domain_force': "[('id', '!=', %s)]" % order.id,
        })
        self.assertEqual(self._count(), before - 1)

    def test_migration_marks_previous_orders_as_handled(self):
        confirmed = self._order()
        confirmed.action_confirm()
        sent = self._order()
        sent.write({'state': 'sent'})
        cart = self._order()
        foreign = self._order(website=self.website_other)
        foreign.action_confirm()
        script = get_module_resource(
            'web_taller4', 'migrations', '16.0.2.0.12', 'post-migrate.py')
        self.assertTrue(script)

        runpy.run_path(script)['migrate'](self.env.cr, '16.0.2.0.10')
        self.env.invalidate_all()

        for order in (confirmed, sent):
            self.assertTrue(order.t4_order_completed)
            self.assertTrue(order.t4_order_handled)
            self.assertTrue(order.t4_order_alert_sent)
            self.assertNotIn(order, self._pending())
        for order in (cart, foreign):
            self.assertFalse(order.t4_order_handled)
            self.assertFalse(order.t4_order_alert_sent)
        # Un carrito anterior que se completa después sí avisa.
        cart.action_confirm()
        self.assertEqual(len(self._mails(cart)), 1)
        self.assertIn(cart, self._pending())
