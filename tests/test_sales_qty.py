from datetime import timedelta
from unittest.mock import patch

from odoo import fields
from odoo.tests import tagged

from .common import T4TransactionCase


@tagged('post_install', '-at_install')
class TestSalesQty(T4TransactionCase):
    """research.md R4: ``product.template.t4_sales_qty`` (units sold in
    confirmed sale and POS lines of the last 90 days), written by the daily
    cron and used by the "Más vendido" sort."""

    def setUp(self):
        super().setUp()
        self.Template = self.env['product.template']
        self.partner = self.env['res.partner'].create({'name': 'T4 Test Buyer'})

    def _order(self, template, qty, confirm=True, days_ago=0, cancel=False):
        order = self.env['sale.order'].create({
            'partner_id': self.partner.id,
            'order_line': [(0, 0, {
                'product_id': template.product_variant_ids[0].id,
                'product_uom_qty': qty,
            })],
        })
        if confirm:
            order.action_confirm()
        if days_ago:
            order.date_order = fields.Datetime.now() - timedelta(days=days_ago)
        if cancel:
            order._action_cancel()
        return order

    def test_cron_counts_confirmed_recent_sales_only(self):
        sold, cancelled, quotation, stale = self.products[:4]
        self._order(sold, 3)
        self._order(sold, 2)
        self._order(sold, 7, days_ago=100)
        self._order(cancelled, 4, cancel=True)
        self._order(quotation, 6, confirm=False)
        stale.t4_sales_qty = 9

        self.Template._t4_cron_update_sales_qty()

        self.assertEqual(sold.t4_sales_qty, 5)
        self.assertEqual(cancelled.t4_sales_qty, 0)
        self.assertEqual(quotation.t4_sales_qty, 0)
        self.assertEqual(stale.t4_sales_qty, 0)

    def test_cron_adds_pos_units(self):
        sold, pos_only = self.products[4:6]
        self._order(sold, 2)
        pos_rows = {sold.id: 1, pos_only.id: 4}
        with patch.object(type(self.Template), '_t4_pos_sales_qty', lambda self, cutoff: pos_rows):
            self.Template._t4_cron_update_sales_qty()
        self.assertEqual(sold.t4_sales_qty, 3)
        self.assertEqual(pos_only.t4_sales_qty, 4)

    def test_pos_query_runs_on_this_database(self):
        cutoff = fields.Datetime.now() - timedelta(days=90)
        self.assertIsInstance(self.Template._t4_pos_sales_qty(cutoff), dict)

    def test_sales_qty_is_indexed_and_sortable(self):
        field = self.Template._fields['t4_sales_qty']
        self.assertTrue(field.store)
        self.assertTrue(field.index)
        self.products[2].t4_sales_qty = 40
        self.products[7].t4_sales_qty = 50
        top = self.Template.search([('id', 'in', self.products.ids)], order='t4_sales_qty desc, id', limit=2)
        self.assertEqual(top, self.products[7] | self.products[2])
        self.assertEqual(top[0], self.products[7])

    def test_cron_record_exists(self):
        cron = self.env.ref('web_taller4.ir_cron_t4_update_sales_qty')
        self.assertTrue(cron.active)
        self.assertEqual(cron.interval_type, 'days')
        self.assertIn('_t4_cron_update_sales_qty', cron.code)
