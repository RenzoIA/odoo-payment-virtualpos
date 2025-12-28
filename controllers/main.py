from odoo import http
from odoo.http import request
import logging

_logger = logging.getLogger(__name__)

class VirtualPOSController(http.Controller):

    @http.route('/payment/virtualpos/return', type='http', auth='public', csrf=False, website=True)
    def virtualpos_return(self, **post):
        _logger.info("VIRTUALPOS RESPONSE: %s", post)
        
        reference = post.get('reference') 
        tx = request.env['payment.transaction'].sudo().search([('reference', '=', reference)], limit=1)
        
        if tx:
            tx._set_done()
            return request.redirect('/payment/status')
        else:
            return request.redirect('/shop/payment')