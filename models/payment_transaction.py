from odoo import models, api, fields, _
from odoo.exceptions import ValidationError
import requests
import logging
import hmac
import hashlib
import json
import base64

_logger = logging.getLogger(__name__)

class PaymentTransaction(models.Model):
    _inherit = 'payment.transaction'

    def _get_jwt_signature(self, payload, api_key, secret_key):
        try:
            header = {"alg": "HS256", "typ": "JWT"}
            header_json = json.dumps(header, separators=(',', ':'), sort_keys=True)
            header_b64 = base64.urlsafe_b64encode(header_json.encode('utf-8')).rstrip(b'=')

            payload_to_sign = payload.copy()
            payload_to_sign['api_key'] = api_key
            
            payload_json = json.dumps(payload_to_sign, separators=(',', ':'), ensure_ascii=False, sort_keys=True)
            payload_b64 = base64.urlsafe_b64encode(payload_json.encode('utf-8')).rstrip(b'=')

            to_sign = header_b64 + b'.' + payload_b64
            signature = hmac.new(
                key=secret_key.encode('utf-8'),
                msg=to_sign,
                digestmod=hashlib.sha256
            ).digest()
            signature_b64 = base64.urlsafe_b64encode(signature).rstrip(b'=')

            return (to_sign + b'.' + signature_b64).decode('utf-8')
        except Exception as e:
            raise ValidationError(str(e))

    def _get_specific_processing_values(self, processing_values):
        res = super()._get_specific_processing_values(processing_values)
        if self.provider_code != 'virtualpos':
            return res

        api_key = (self.provider_id.virtualpos_api_key or '').strip()
        secret_key = (self.provider_id.virtualpos_secret_key or '').strip()
        commerce_code = (self.provider_id.virtualpos_commerce_code or '').strip()
        api_url = (self.provider_id.virtualpos_endpoint_url or "https://api.virtualpos-sandbox.com").strip().rstrip('/')

        if api_url.endswith('/api'):
            api_url = api_url[:-4]

        if not api_key or not secret_key:
            raise ValidationError("Missing VirtualPOS credentials")

        partner = self.partner_id
        first_name = partner.name.split(' ')[0] if partner.name else "User"
        last_name = ' '.join(partner.name.split(' ')[1:]) if partner.name and len(partner.name.split(' ')) > 1 else "Name"
        
        base_url = self.get_base_url()
        return_url_raw = f"{base_url}/payment/virtualpos/return"
        return_url_b64 = base64.b64encode(return_url_raw.encode('utf-8')).decode('utf-8')
        
        payload = {
            "amount": int(self.amount),
            "currency": self.currency_id.name,
            "order_id": self.reference,
            "description": f"Order {self.reference}",
            "merchant_internal_code": self.reference,
            "email": partner.email or "user@example.com",
            "first_name": first_name,
            "last_name": last_name,
            "social_id": "1-9", 
            "phone": partner.phone or "999999999",
            "return_url": return_url_b64,
            "callback_url": return_url_b64
        }
        
        if commerce_code:
            payload['commerce_code'] = commerce_code

        jwt_token = self._get_jwt_signature(payload, api_key, secret_key)

        headers = {
            "Content-Type": "application/json",
            "Authorization": api_key, 
            "Signature": jwt_token,
            "User-Agent": "Odoo/18.0"
        }

        try:
            endpoint = f"{api_url}/v3/payment/"
            request_body = json.dumps(payload, separators=(',', ':'), ensure_ascii=False, sort_keys=True).encode('utf-8')
            
            response = requests.post(endpoint, data=request_body, headers=headers, timeout=20)
            
            if response.status_code not in [200, 201]:
                raise ValidationError(f"VirtualPOS Error ({response.status_code}): {response.text}")

            data = response.json()
            
            if data.get('url_redirect'):
                return {'provider_code': 'virtualpos', 'api_url': data['url_redirect']}

            uuid = data.get('payment', {}).get('order', {}).get('uuid') or data.get('uuid')
            if not uuid:
                raise ValidationError("UUID not received")

            endpoint_checkout = f"{api_url}/v3/payment/{uuid}/webcheckout"
            
            payload_checkout = {
                "return_url": return_url_b64,
                "payment_method": "all"
            }
            
            jwt_checkout = self._get_jwt_signature(payload_checkout, api_key, secret_key)
            headers['Signature'] = jwt_checkout
            
            request_checkout = json.dumps(payload_checkout, separators=(',', ':'), ensure_ascii=False, sort_keys=True).encode('utf-8')
            response_checkout = requests.post(endpoint_checkout, data=request_checkout, headers=headers, timeout=20)
            
            if response_checkout.status_code not in [200, 201]:
                 raise ValidationError(f"Checkout Error: {response_checkout.text}")

            payment_url = response_checkout.json().get('url_redirect')
            
            return {
                'provider_code': 'virtualpos',
                'api_url': payment_url,
            }

        except Exception as e:
            _logger.exception("VIRTUALPOS EXCEPTION")
            raise ValidationError(str(e))