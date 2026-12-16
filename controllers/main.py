from odoo import http
from odoo.http import request
from odoo.osv import expression
from odoo.addons.http_routing.models.ir_http import slug
from odoo.addons.website_sale.controllers.main import WebsiteSale
from odoo.addons.website_sale_wishlist.controllers.main import WebsiteSaleWishlist

from ..models.product_template import t4_normalize

# Sort options of the Taller4 listing (FR-016): (order, label).
T4_SORT_OPTIONS = [
    ('website_sequence asc', 'Destacados'),
    ('t4_sales_qty desc', 'Más vendido'),
    ('create_date desc', 'Más nuevo'),
    ('name asc', 'Nombre A–Z'),
    ('name desc', 'Nombre Z–A'),
    ('list_price asc', 'Precio: menor a mayor'),
    ('list_price desc', 'Precio: mayor a menor'),
]

# Price ranges of the "Precio" filter (PDF pp. 10–11): (min, max, label);
# 0 means "no bound", as in the native min_price / max_price parameters.
T4_PRICE_RANGES = [
    (0, 15000, 'Hasta $15.000'),
    (15000, 30000, '$15.000 – $30.000'),
    (30000, 50000, '$30.000 – $50.000'),
    (50000, 0, 'Más de $50.000'),
]

# Brands shown before "Ver todas (N)" in the brand filter.
T4_BRANDS_VISIBLE = 6


class Taller4Marcas(http.Controller):

    @http.route(['/marcas'], type='http', auth='public', website=True, sitemap=True)
    def marcas(self, categoria=None, **kw):
        if not request.website._t4_is_taller4():
            raise request.not_found()
        try:
            category_id = int(categoria or 0)
        except (TypeError, ValueError):
            category_id = 0
        category = request.env['product.public.category'].sudo().search(
            request.website.website_domain() + [('id', '=', category_id)], limit=1)
        marcas = request.website._t4_brands_rotated(category, require_logo=False)
        return request.render('web_taller4.t4_marcas_page', {
            'marcas': marcas, 'selected_category': category,
        })

    @http.route(['/coleccion/nuevo', '/coleccion/nuevo/page/<int:page>'], type='http', auth='public', website=True, sitemap=True)
    def coleccion_nuevo(self, page=0, **kw):
        if not request.website._t4_is_taller4():
            raise request.not_found()
        products = request.website._t4_reference_products(limit=None)
        pager = request.website.pager(url='/coleccion/nuevo', total=len(products), page=page, step=12)
        productos = products[pager['offset']:pager['offset'] + 12]
        return request.render('web_taller4.t4_coleccion_nuevo_page', {
            'productos': productos, 'pager': pager,
        })


class WebsiteSaleMarca(WebsiteSale):
    """Shop extensions (contracts/routes.md): ``marca_ids`` (``marca_id``
    kept as an alias on every website, as before), and on Taller4 only
    ``subcateg``, ``ofertas``, the extra sort options and the listing
    values of ``web_taller4.t4_products_listing``."""

    # -- request parameters ------------------------------------------------

    @staticmethod
    def _t4_is_taller4():
        website = getattr(request, 'website', None)
        return bool(website) and website._t4_is_taller4()

    @staticmethod
    def _t4_param_ids(name):
        """Ids of a query parameter given as ``a,b`` and/or repeated."""
        values = request.httprequest.args.getlist(name)
        if not values and request.params.get(name):
            values = [request.params[name]]
        ids = []
        for value in values:
            for part in str(value).split(','):
                part = part.strip()
                if part.isdigit():
                    ids.append(int(part))
        return list(dict.fromkeys(ids))

    def _get_marca_id(self):
        """Legacy single-brand parameter, kept on every website."""
        ids = self._t4_param_ids('marca_id')
        return ids[0] if ids else False

    def _t4_marca_ids(self):
        ids = []
        if self._t4_is_taller4():
            ids = self._t4_param_ids('marca_ids')
        marca_id = self._get_marca_id()
        if marca_id and marca_id not in ids:
            ids.append(marca_id)
        return ids

    def _t4_subcateg_ids(self):
        return self._t4_param_ids('subcateg') if self._t4_is_taller4() else []

    def _t4_ofertas(self):
        return self._t4_is_taller4() and request.params.get('ofertas') in ('1', 'true', 'True')

    # -- search ---------------------------------------------------------------

    def _get_search_options(self, category=None, attrib_values=None, pricelist=None,
                            min_price=0.0, max_price=0.0, conversion_rate=1, **post):
        options = super()._get_search_options(
            category=category, attrib_values=attrib_values, pricelist=pricelist,
            min_price=min_price, max_price=max_price, conversion_rate=conversion_rate, **post)
        options['t4_marca_ids'] = self._t4_marca_ids()
        if self._t4_is_taller4():
            options['t4_subcateg_ids'] = self._t4_subcateg_ids()
            options['t4_ofertas'] = self._t4_ofertas()
            options['t4_pricelist_id'] = pricelist.id if pricelist else False
        return options

    def _add_search_subdomains_hook(self, search):
        # Price-range bounds use this domain: match the normalized text too.
        subdomains = super()._add_search_subdomains_hook(search)
        if self._t4_is_taller4():
            return expression.OR([subdomains, [('t4_search_text', 'ilike', t4_normalize(search))]]) \
                if subdomains else [('t4_search_text', 'ilike', t4_normalize(search))]
        return subdomains

    def _get_search_domain(self, search, category, attrib_values, search_in_description=True):
        domain = super()._get_search_domain(search, category, attrib_values, search_in_description)
        extra = []
        marca_ids = self._t4_marca_ids()
        if marca_ids:
            extra.append([('marca_id', 'in', marca_ids)])
        if self._t4_subcateg_ids():
            extra.append([('public_categ_ids', 'child_of', self._t4_subcateg_ids())])
        if self._t4_ofertas():
            pricelist = request.website.get_current_pricelist()
            extra.append(request.env['product.template']._t4_offer_prefilter_domain(pricelist))
        return expression.AND([domain] + extra) if extra else domain

    def _get_search_order(self, post):
        if self._t4_is_taller4():
            allowed = [order for order, _label in T4_SORT_OPTIONS]
            if post.get('order') not in allowed:
                post = dict(post, order=request.website.shop_default_sort)
        return super()._get_search_order(post)

    def _shop_lookup_products(self, attrib_set, options, post, search, website):
        fuzzy_search_term, product_count, search_result = super()._shop_lookup_products(
            attrib_set, options, post, search, website)
        if options.get('t4_ofertas'):
            # Confirm the SQL pre-filter with the real website price.
            pricelist = request.env['product.pricelist'].browse(options.get('t4_pricelist_id'))
            search_result = request.env['product.template']._t4_offer_products(
                website, pricelist, search_result)
            product_count = len(search_result)
        return fuzzy_search_term, product_count, search_result

    def _shop_get_query_url_kwargs(self, category, search, min_price, max_price, attrib=None, order=None, **post):
        kwargs = super()._shop_get_query_url_kwargs(category, search, min_price, max_price,
                                                    attrib=attrib, order=order, **post)
        if self._t4_is_taller4():
            kwargs['marca_ids'] = ','.join(map(str, self._t4_marca_ids())) or None
            kwargs['subcateg'] = ','.join(map(str, self._t4_subcateg_ids())) or None
            kwargs['ofertas'] = 1 if self._t4_ofertas() else None
        else:
            kwargs['marca_id'] = self._get_marca_id() or None
        return kwargs

    # -- listing ---------------------------------------------------------------

    @http.route()
    def shop(self, page=0, category=None, search='', min_price=0.0, max_price=0.0, ppg=False, **post):
        response = super().shop(page=page, category=category, search=search,
                                min_price=min_price, max_price=max_price, ppg=ppg, **post)
        if not hasattr(response, 'qcontext'):
            return response
        if self._t4_is_taller4():
            response.qcontext.update(self._t4_listing_values(response.qcontext))
        else:
            marca_id = self._get_marca_id()
            marca = marca_id and request.env['method_minori.marcas'].sudo().browse(marca_id).exists()
            if marca:
                response.qcontext['t4_marca'] = marca
        return response

    def _t4_listing_values(self, values):
        """Values of the Taller4 listing (PDF pp. 10–11)."""
        website = request.website
        category = values.get('category')
        args = request.httprequest.args
        url = '/shop/category/%s' % slug(category) if category else '/shop'

        # Pager rebuilt from the query string, so every filter (repeated
        # params and native price bounds included) is kept on every page.
        url_args = {key: (vals if len(vals) > 1 else vals[0]) for key, vals in args.lists() if key != 'page'}
        old_pager = values['pager']
        pager = website.pager(url=url, total=values['search_count'], page=old_pager['page']['num'],
                              step=values['ppg'], scope=5, url_args=url_args)

        tree = website._t4_category_tree()
        top = category.parents_and_self[:1] if category else request.env['product.public.category']
        chips = next((children for parent, children in tree if parent == top), top.browse())
        model_categs = category.child_id.filtered_domain(website.website_domain()) if category else category

        marca_ids = self._t4_marca_ids()
        brands = self._t4_filter_brands(category, marca_ids)

        price_ranges = []
        current = (self._t4_float(args.get('min_price')), self._t4_float(args.get('max_price')))
        for low, high, label in T4_PRICE_RANGES:
            active = any(current) and current == (low, high)
            price_ranges.append({
                'label': label,
                'active': active,
                # A second click on the active range removes it.
                'url': values['keep'](url, min_price=0 if active else low, max_price=0 if active else high),
            })

        if category:
            title = category.name
        elif self._t4_ofertas():
            title = 'Ofertas'
        elif len(marca_ids) == 1:
            title = request.env['method_minori.marcas'].sudo().browse(marca_ids).exists().name or 'Tienda'
        elif values.get('search'):
            title = 'Resultados para «%s»' % (values.get('original_search') or values['search'])
        else:
            title = 'Tienda'

        products = values['products']
        offset = pager['offset']
        order = request.params.get('order') or ''
        return {
            'pager': pager,
            't4_url': url,
            't4_title': title,
            't4_top_category': top,
            't4_tabs': [parent for parent, _children in tree],
            't4_chips': chips,
            't4_model_categs': model_categs,
            't4_subcateg_ids': self._t4_subcateg_ids(),
            't4_marca_ids': marca_ids,
            't4_filter_brands': brands,
            't4_brands_visible': T4_BRANDS_VISIBLE,
            't4_price_ranges': price_ranges,
            't4_ofertas': self._t4_ofertas(),
            't4_sort_options': [
                {'label': label, 'selected': order == value or (not order and value == website.shop_default_sort),
                 'url': values['keep'](url, order=value)}
                for value, label in T4_SORT_OPTIONS
            ],
            't4_first': offset + 1 if products else 0,
            't4_last': offset + len(products),
            't4_has_filters': bool(values.get('attrib_values') or marca_ids or self._t4_subcateg_ids()
                                   or args.get('min_price') or args.get('max_price')),
            't4_clear_url': values['keep'](url, attrib=0, marca_ids=0, marca_id=0, subcateg=0,
                                           min_price=0, max_price=0),
        }

    @staticmethod
    def _t4_float(value):
        try:
            return float(value or 0)
        except ValueError:
            return 0.0

    def _t4_filter_brands(self, category, selected_ids):
        """``[(id, name)]`` of the brand filter: brands with published
        products (under ``category``), in the rotating order of the Home
        strip (US2-8), including when brands are selected. Read with sudo: only id and
        name are exposed."""
        website = request.website
        if category:
            brands = website._t4_brands_rotated(category=category, require_logo=False)
        else:
            brands = website._t4_brands_rotated(require_logo=False)
            groups = request.env['product.template'].sudo().read_group(
                website.sale_product_domain() + [('is_published', '=', True), ('marca_id', '!=', False)],
                ['marca_id'], ['marca_id'])
            with_products = {group['marca_id'][0] for group in groups if group['marca_id']}
            brands = brands.filtered(lambda brand: brand.id in with_products)
        return [(brand.id, brand.name) for brand in brands]


class T4WebsiteSaleWishlist(WebsiteSaleWishlist):
    """Favorites on Taller4 (FR-022a): an empty favorites page instead of
    the native redirect to /shop, and removal by product for the product
    page heart. Other websites keep the native behaviour."""

    @http.route()
    def get_wishlist(self, count=False, **kw):
        if count or not request.website._t4_is_taller4():
            return super().get_wishlist(count=count, **kw)
        wishes = request.env['product.wishlist'].with_context(display_default_code=False).current()
        return request.render('website_sale_wishlist.product_wishlist', {'wishes': wishes})

    @http.route(['/t4/wishlist/remove'], type='json', auth='public', website=True)
    def t4_wishlist_remove(self, product_id, **kw):
        """Remove ``product_id`` (a variant) from the visitor's favorites;
        guests only reach the favorites of their session."""
        if not request.website._t4_is_taller4():
            return False
        try:
            product_id = int(product_id)
        except (TypeError, ValueError):
            return False
        wishes = request.env['product.wishlist'].current().filtered(
            lambda wish: wish.product_id.id == product_id)
        if request.website.is_public_user():
            session_ids = request.session.get('wishlist_ids') or []
            request.session['wishlist_ids'] = [wish_id for wish_id in session_ids if wish_id not in wishes.ids]
            wishes.sudo().unlink()
        else:
            wishes.unlink()
        return True
