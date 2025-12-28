/** @odoo-module */

import paymentForm from '@payment/js/payment_form';

paymentForm.include({
    async _processRedirectFlow(providerCode) {
        if (providerCode === 'virtualpos') {
            let url = null;
            for (let i = 0; i < arguments.length; i++) {
                const arg = arguments[i];
                if (arg && typeof arg === 'object') {
                    if (arg.api_url) { url = arg.api_url; break; }
                    if (arg.result && arg.result.api_url) { url = arg.result.api_url; break; }
                    if (arg.processingValues && arg.processingValues.api_url) { url = arg.processingValues.api_url; break; }
                }
            }

            if (url) {
                window.location.replace(url);
                return new Promise(() => {});
            }
        }
        return this._super(...arguments);
    }
});