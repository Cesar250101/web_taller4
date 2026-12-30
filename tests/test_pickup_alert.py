from unittest.mock import patch

from odoo.tests import tagged
from odoo.tests.common import TransactionCase
from odoo.tools.safe_eval import safe_eval


@tagged('post_install', '-at_install')
class TestPickupAlert(TransactionCase):
    """Aviso al equipo de tienda cuando se confirma un pedido con retiro."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.group = cls.env.ref('web_taller4.group_t4_store_team')
        Users = cls.env['res.users'].with_context(no_reset_password=True)
        cls.store_user = Users.create({
            'name': 'T4 Store Member', 'login': 't4_store_member',
            'email': 'store.member@example.com',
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

    def _order(self, method='pickup'):
        return self.env['sale.order'].create({
            'partner_id': self.customer.id,
            't4_delivery_method': method,
            'order_line': [(0, 0, {'product_id': self.product.id, 'product_uom_qty': 3})],
        })

    def _mails(self, order):
        return self.env['mail.mail'].sudo().search([
            ('model', '=', 'sale.order'), ('res_id', '=', order.id),
            ('recipient_ids', 'in', self.store_user.partner_id.ids),
        ])

    def _count(self, user=None):
        return self.env['sale.order'].with_user(user or self.store_user).t4_pickup_pending_count()

    def test_group_can_see_all_orders(self):
        self.assertIn(
            self.env.ref('sales_team.group_sale_salesman_all_leads'), self.group.implied_ids)

    def test_pickup_queues_one_email(self):
        order = self._order()
        order.action_confirm()
        mail = self._mails(order)
        self.assertEqual(len(mail), 1)
        self.assertEqual(mail.state, 'outgoing')
        self.assertEqual(mail.recipient_ids, self.store_user.partner_id)
        self.assertIn(order.name, mail.subject)
        body = str(mail.body_html)
        for expected in (order.name, 'T4 Cliente', '+56 9 2222 2222', 'T4 Alert Product',
                         '/web#id=%s&amp;model=sale.order&amp;view_type=form' % order.id):
            self.assertIn(expected, body)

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

    def test_shipping_queues_no_email(self):
        for method in ('shipping', False):
            order = self._order(method)
            order.action_confirm()
            self.assertFalse(self._mails(order))

    def test_confirming_again_queues_no_second_email(self):
        order = self._order()
        order.action_confirm()
        order.write({'state': 'draft'})
        order.action_confirm()
        self.assertEqual(len(self._mails(order)), 1)

    def test_no_recipient_logs_warning_and_confirms(self):
        self.group.write({'users': [(5, 0, 0)]})
        order = self._order()
        with self.assertLogs('odoo.addons.web_taller4.models.sale_order', 'WARNING'):
            order.action_confirm()
        self.assertIn(order.state, ('sale', 'done'))

    def test_mail_failure_does_not_block_confirmation(self):
        order = self._order()
        with patch.object(type(self.env['mail.template']), 'send_mail',
                          side_effect=ValueError('boom')), \
                self.assertLogs('odoo.addons.web_taller4.models.sale_order', 'ERROR'):
            order.action_confirm()
        self.assertIn(order.state, ('sale', 'done'))

    def test_count_includes_only_confirmed_unhandled_pickups(self):
        before = self._count()
        pickup = self._order()
        self.assertEqual(self._count(), before, 'Un presupuesto no cuenta')
        pickup.action_confirm()
        self._order('shipping').action_confirm()
        self.assertEqual(self._count(), before + 1)
        pickup.with_user(self.store_user).action_t4_mark_pickup_handled()
        self.assertTrue(pickup.t4_pickup_handled)
        self.assertEqual(self._count(), before)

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

    def test_pending_action_lists_the_pending_orders(self):
        pending = self._order()
        pending.action_confirm()
        handled = self._order()
        handled.action_confirm()
        handled.action_t4_mark_pickup_handled()
        action = self.env.ref('web_taller4.action_t4_pickup_pending')
        domain = safe_eval(action.domain)
        found = self.env['sale.order'].search(domain)
        self.assertIn(pending, found)
        self.assertNotIn(handled, found)
