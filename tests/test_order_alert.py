import runpy
from unittest.mock import patch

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
        cls.group = cls.env.ref('web_taller4.group_t4_store_team')
        Users = cls.env['res.users'].with_context(no_reset_password=True)
        cls.store_user = Users.create({
            'name': 'T4 Store Member', 'login': 't4_store_member',
            'email': 'store.member@example.com',
            'company_id': cls.website_taller4.company_id.id,
            'company_ids': [(6, 0, cls.website_taller4.company_id.ids)],
            'groups_id': [(6, 0, [cls.env.ref('base.group_user').id, cls.group.id])],
        })
        cls.other_user = Users.create({
            'name': 'T4 Outsider', 'login': 't4_outsider',
            'email': 'outsider@example.com',
            'groups_id': [(6, 0, [
                cls.env.ref('base.group_user').id,
                cls.env.ref('sales_team.group_sale_salesman_all_leads').id,
            ])],
        })
        # Solo el usuario de la prueba integra el equipo.
        cls.group.write({'users': [(6, 0, [cls.store_user.id])]})
        cls.customer = cls.env['res.partner'].create({
            'name': 'T4 Cliente <script>alert(1)</script>',
            'phone': '+56 9 2222 2222',
            'email': 'customer@example.com',
        })
        cls.product = cls.env['product.product'].create({
            'name': 'T4 Alert Product <b>x</b>', 'type': 'consu', 'list_price': 1000,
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
            ('recipient_ids', 'in', self.store_user.partner_id.ids),
        ])

    def _pending(self):
        action = self.env.ref('web_taller4.action_t4_orders_pending')
        return self.env['sale.order'].search(safe_eval(action.domain))

    def _count(self, user=None):
        return self.env['sale.order'].with_user(user or self.store_user).t4_pending_order_count()

    def test_group_can_see_all_orders(self):
        self.assertIn(
            self.env.ref('sales_team.group_sale_salesman_all_leads'), self.group.implied_ids)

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
            self.assertEqual(mail.recipient_ids, self.store_user.partner_id)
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

    def test_no_recipient_logs_warning_and_stays_pending(self):
        self.group.write({'users': [(5, 0, 0)]})
        order = self._order()
        with self.assertLogs('odoo.addons.web_taller4.models.sale_order', 'WARNING'):
            order.action_confirm()
        self.assertIn(order.state, ('sale', 'done'))
        self.assertIn(order, self._pending())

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

    def test_count_is_false_for_non_members(self):
        self._order().action_confirm()
        self.assertIs(self._count(self.other_user), False)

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
