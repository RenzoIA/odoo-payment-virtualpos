from odoo import fields, models

class PaymentProvider(models.Model):
    _inherit = 'payment.provider'

    code = fields.Selection(
        selection_add=[('virtualpos', "VirtualPOS")], ondelete={'virtualpos': 'set default'}
    )
    
    virtualpos_commerce_code = fields.Char(string="Commerce Code", required_if_provider='virtualpos')
    virtualpos_api_key = fields.Char(string="API Key", required_if_provider='virtualpos')
    virtualpos_secret_key = fields.Char(string="Secret Key", required_if_provider='virtualpos')
    
    virtualpos_endpoint_url = fields.Char(
        string="API URL", 
        default="https://api.virtualpos-sandbox.com"
    )

    def _get_supported_payment_method_codes(self):
        res = super()._get_supported_payment_method_codes()
        if self.code == 'virtualpos':
            res.append('virtualpos')
        return res