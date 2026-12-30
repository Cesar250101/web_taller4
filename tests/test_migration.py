from odoo.tests import tagged

from .common import T4TransactionCase

TOP_MENU = [
    ('LO NUEVO', '/coleccion/nuevo'),
    ('CATEGORÍAS', '/shop'),
    ('MARCAS', '/marcas'),
    ('OFERTAS', '/shop?ofertas=1'),
    ('SÉ PARTE', '/se-parte'),
    ('CONTACTO', '/contacto#contact'),
]


@tagged('post_install', '-at_install')
class TestHomeMigration(T4TransactionCase):
    """T040 / research.md R12: the 16.0.2.0.1 post-migration steps, which
    live in ``website._t4_upgrade_home()`` so they can be tested."""

    def _edit_in_editor(self, xmlid, website):
        """Simulate a website-editor save: the write in a website context
        creates a website-specific copy (COW) of the generic view."""
        view = self.env.ref(xmlid)
        arch = view.arch_db
        end = arch.rindex('</t>')
        view.with_context(website_id=website.id).write({
            'arch_db': arch[:end] + '<p class="t4-edited-marker">editado</p>' + arch[end:],
        })
        return self.env['ir.ui.view'].search([
            ('key', '=', view.key), ('website_id', '=', website.id)])

    def _backups(self):
        return self.env['ir.attachment'].sudo().search([
            ('res_model', '=', 'website'),
            ('name', '=like', 'web_taller4_backup_%'),
        ])

    def test_edited_copies_are_backed_up_and_removed(self):
        taller4 = self.website_taller4
        copy = self._edit_in_editor('web_taller4.s_t4_hero', taller4)
        self.assertEqual(len(copy), 1)
        copy_id, copy_arch = copy.id, copy.arch_db
        other_copy = self._edit_in_editor('web_taller4.s_t4_hero', self.website_other)
        before = self._backups()

        result = self.env['website']._t4_upgrade_home()

        self.assertGreaterEqual(result['views_reset'], 1)
        self.assertFalse(self.env['ir.ui.view'].browse(copy_id).exists())
        # Another website's copy is never touched.
        self.assertTrue(other_copy.exists())
        new_backups = self._backups() - before
        backup = new_backups.filtered(lambda a: str(copy_id) in a.name)
        self.assertEqual(len(backup), 1)
        self.assertEqual(backup.res_id, taller4.id)
        self.assertIn('t4-edited-marker', backup.raw.decode())
        self.assertEqual(backup.raw.decode(), copy_arch)

    def test_cookie_bar_and_top_menu(self):
        taller4 = self.website_taller4
        taller4.cookies_bar = False
        other_menus = self.env['website.menu'].search([('website_id', '=', self.website_other.id)])
        other_snapshot = other_menus.read(['name', 'url', 'parent_id', 'sequence'])

        self.env['website']._t4_upgrade_home()

        self.assertTrue(taller4.cookies_bar)
        children = taller4.menu_id.child_id.sorted('sequence')
        self.assertEqual([(m.name, m.url) for m in children], TOP_MENU)
        self.assertTrue(all(m.website_id == taller4 for m in children))
        self.assertEqual(
            self.env['website.menu'].search([('website_id', '=', self.website_other.id)])
            .read(['name', 'url', 'parent_id', 'sequence']),
            other_snapshot)

    def test_second_run_changes_nothing(self):
        self._edit_in_editor('web_taller4.s_t4_hero', self.website_taller4)
        self.env['website']._t4_upgrade_home()
        menus = self.website_taller4.menu_id.child_id
        backups = self._backups()

        result = self.env['website']._t4_upgrade_home()

        self.assertEqual(result, {'views_reset': 0, 'menu_rebuilt': False, 'cookies_bar_set': False})
        self.assertEqual(self.website_taller4.menu_id.child_id, menus)
        self.assertEqual(self._backups(), backups)
