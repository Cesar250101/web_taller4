from odoo.tests import tagged

from .common import T4TransactionCase


@tagged('post_install', '-at_install')
class TestWebsiteSettings(T4TransactionCase):
    """Guard helper and website settings (data-model.md, website)."""

    def test_is_taller4_only_for_taller4(self):
        self.assertTrue(self.website_taller4._t4_is_taller4())
        self.assertFalse(self.website_other._t4_is_taller4())

    def test_contact_email_default(self):
        # data-model.md website.t4_contact_email
        self.assertEqual(self.website_other.t4_contact_email, 'contacto@taller4.cl')

    def test_community_url_default_empty(self):
        # data-model.md website.t4_community_url
        self.assertFalse(self.website_other.t4_community_url)

    def test_wishlist_switch_off_covers_edited_header_and_is_idempotent(self):
        Website = self.env['website']
        View = self.env['ir.ui.view'].with_context(active_test=False)
        website = Website.create({'name': 'Edited Header Site'})
        # Editing the header in the website editor COWs it; Odoo then also
        # creates an active website-specific copy of the wishlist header child.
        header = self.env.ref('website_sale.template_header_default')
        header.with_context(website_id=website.id).write({'arch': header.arch})
        wishlist_copies = View.search([
            ('website_id', '=', website.id),
            ('key', '=like', 'website_sale_wishlist.%'),
        ])
        self.assertTrue(wishlist_copies.filtered('active'), 'precondition: an active copy exists')

        changed = Website._t4_disable_wishlist_on_other_websites(website)
        self.assertGreater(changed, 0)
        copies = View.search([
            ('website_id', '=', website.id),
            ('key', '=like', 'website_sale_wishlist.%'),
        ])
        self.assertTrue(copies)
        self.assertFalse(copies.filtered('active'))
        self.assertEqual(len(copies), len(set(copies.mapped('key'))), 'no duplicates')

        # Second run changes nothing; Taller4 never gets copies.
        self.assertEqual(Website._t4_disable_wishlist_on_other_websites(website), 0)
        self.assertEqual(Website._t4_disable_wishlist_on_other_websites(self.website_taller4), 0)
        self.assertFalse(View.search_count([
            ('website_id', '=', self.website_taller4.id),
            ('key', '=like', 'website_sale_wishlist.%'),
        ]))

    def test_settings_expose_fields(self):
        settings = self.env['res.config.settings'].create({
            'website_id': self.website_taller4.id,
        })
        settings.t4_community_url = 'https://example.com/portal'
        settings.t4_contact_email = 'buzon@example.com'
        settings.execute()
        self.assertEqual(self.website_taller4.t4_community_url, 'https://example.com/portal')
        self.assertEqual(self.website_taller4.t4_contact_email, 'buzon@example.com')
