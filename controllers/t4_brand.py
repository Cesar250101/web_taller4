from odoo import http
from odoo.http import request

# One day: logos rarely change, and the URL is stable per brand.
LOGO_MAX_AGE = 86400


class T4BrandController(http.Controller):

    @http.route('/t4/marca/<int:marca_id>/logo', type='http', auth='public',
                website=True, sitemap=False)
    def t4_brand_logo(self, marca_id, **kwargs):
        """Logo of an active brand (contracts/routes.md). Read with sudo:
        the public user has no access to ``method_minori.marcas``, and only
        ``marca_imagen`` leaves the server."""
        brand = request.env['method_minori.marcas'].sudo().search(
            [('id', '=', marca_id), ('active', '=', True)], limit=1)
        if not brand or not brand.marca_imagen:
            raise request.not_found()
        stream = request.env['ir.binary']._get_image_stream_from(brand, 'marca_imagen')
        return stream.get_response(max_age=LOGO_MAX_AGE)
