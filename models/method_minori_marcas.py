"""Brands and categories in the Taller4 search and autocomplete (FR-020,
research.md R3/R6).

Brands live in ``method_minori.marcas``, which public users cannot read (it
holds commission and rent data). They are searched with sudo and only the
name, the logo URL and the listing link are ever returned.
"""
from odoo import models
from odoo.osv import expression

from .product_template import t4_normalize
from .website import T4_BRAND_LOGOS, t4_brand_key


def _t4_normalized_match(model, domain, field='name'):
    """``search_extra`` callback of the website search: ids of the records
    of ``domain`` whose normalized ``field`` contains the normalized term,
    so "decoracion" finds "Decoración" with ``unaccent`` off."""
    def extra(env, term):
        needle = t4_normalize(term)
        if not needle:
            return expression.FALSE_DOMAIN
        rows = env[model].sudo().search_read(domain, [field])
        ids = [row['id'] for row in rows if needle in t4_normalize(row[field])]
        return [('id', 'in', ids)]
    return extra


class MethodMinoriMarcas(models.Model):
    _name = 'method_minori.marcas'
    _inherit = ['method_minori.marcas', 'website.searchable.mixin']

    def _search_get_detail(self, website, order, options):
        domain = [('active', '=', True), ('company_id', '=', website.company_id.id)]
        mapping = {
            'name': {'name': 'name', 'type': 'text', 'match': True},
            'website_url': {'name': 'website_url', 'type': 'text', 'truncate': False},
        }
        if options.get('displayImage'):
            mapping['image_url'] = {'name': 'image_url', 'type': 'html'}
        return {
            'model': 'method_minori.marcas',
            'base_domain': [domain if website._t4_is_taller4() else expression.FALSE_DOMAIN],
            'search_fields': ['name'],
            'search_extra': _t4_normalized_match('method_minori.marcas', domain),
            'fetch_fields': ['id', 'name'],
            'mapping': mapping,
            'icon': 'fa-tag',
            'requires_sudo': True,
            'order': 'name desc, id desc' if 'name desc' in (order or '') else 'name asc, id desc',
        }

    def _search_render_results(self, fetch_fields, mapping, icon, limit):
        # Only id and name are read (``fetch_fields``); the link and the logo
        # URL are built here: the brand's own image (/t4/marca/<id>/logo) when
        # it has one, else the artwork shipped with the module (research.md
        # R15), else no thumbnail.
        results_data = super()._search_render_results(['id', 'name'], mapping, icon, limit)
        with_logo = set(self.with_context(bin_size=True).filtered('marca_imagen').ids)
        names = {brand.id: brand.name for brand in self}
        for data in results_data:
            data['website_url'] = '/shop?marca_ids=%s' % data['id']
            if 'image_url' in mapping:
                if data['id'] in with_logo:
                    data['image_url'] = '/t4/marca/%s/logo' % data['id']
                else:
                    data['image_url'] = T4_BRAND_LOGOS.get(
                        t4_brand_key(names.get(data['id'], '')), False)
        return results_data


class Website(models.Model):
    _inherit = 'website'

    def _search_get_details(self, search_type, order, options):
        """On Taller4, add brands to the product search (right before the
        products, so they are not cut by the autocomplete limit) and match
        category names without accents."""
        result = super()._search_get_details(search_type, order, options)
        if not self._t4_is_taller4():
            return result
        if search_type in ('products', 'all'):
            detail = self.env['method_minori.marcas']._search_get_detail(self, order, options)
            index = next((i for i, d in enumerate(result) if d['model'] == 'product.template'), len(result))
            result.insert(index, detail)
        for detail in result:
            if detail['model'] == 'product.public.category' and 'search_extra' not in detail:
                detail['search_extra'] = _t4_normalized_match(
                    'product.public.category', self.website_domain())
        return result
