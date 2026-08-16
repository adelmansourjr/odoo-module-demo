{
    'name': 'Operations Request & Approval Hub',
    'version': '19.0.2.0.0',
    'category': 'Operations',
    'summary': 'Structured internal requests, approvals, fulfillment, and audit trail',
    'description': 'Configurable internal request intake, approval, fulfillment, SLA visibility, and audit history.',
    'author': 'Operations Product Team',
    'license': 'LGPL-3',
    'depends': ['base', 'mail', 'web'],
    'data': [
        'security/operations_request_security.xml',
        'security/ir.model.access.csv',
        'data/operations_request_data.xml',
        'views/operations_request_type_views.xml',
        'views/operations_request_team_views.xml',
        'views/operations_request_views.xml',
        'views/operations_request_menus.xml',
    ],
    'demo': [
        'demo/operations_request_demo.xml',
    ],
    'installable': True,
    'application': True,
}
