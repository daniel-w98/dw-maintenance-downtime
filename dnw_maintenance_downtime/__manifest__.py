{
    "name": "Equipment Downtime",
    "version": "17.0.1.0.0",
    "summary": "Machine downtime after a machine breakdown: record when a machine stops and works again, and see downtime, availability, MTTR and MTBF in hours",
    "category": "Manufacturing/Maintenance",
    "author": "Daniel Widjojo, danielwidjojo.dev",
    "website": "https://danielwidjojo.dev",
    "support": "hello@danielwidjojo.dev",
    "license": "LGPL-3",
    "depends": ["maintenance"],
    "data": [
        "security/ir.model.access.csv",
        "security/rules.xml",
        "views/maintenance_stop_views.xml",
        "views/maintenance_views.xml",
    ],
    "assets": {
        "web.assets_backend": ["dnw_maintenance_downtime/static/src/**/*"],
    },
    "images": ["static/description/cover.png"],
    "installable": True,
}
