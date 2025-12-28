{
    "name": "VirtualPOS Payment Provider",
    "version": "18.0.3.0.0",
    "category": "Accounting/Payment Providers",
    "depends": ["base", "payment", "account", "website_sale"],
    "data": [
        "views/payment_provider_views.xml",
        "data/payment_provider_data.xml",
        "security/ir.model.access.csv",
    ],
    "assets": {
        "web.assets_frontend": [
            "payment_virtualpos/static/src/js/virtualpos_redirect.js",
        ],
    },
    "license": "LGPL-3",
    "installable": True,
    "application": False,
}