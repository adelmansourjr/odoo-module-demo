from odoo import api, fields, models
from odoo.exceptions import ValidationError


class OperationsRequestType(models.Model):
    _name = 'operations.request.type'
    _description = 'Operations Request Type'
    _order = 'sequence, name, id'

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True, index=True)
    active = fields.Boolean(default=True)
    sequence = fields.Integer(default=10)
    category = fields.Selection([
        ('finance', 'Finance'),
        ('it', 'IT'),
        ('hr', 'HR'),
        ('facilities', 'Facilities'),
        ('general', 'General Operations'),
    ], required=True, default='general')
    description = fields.Html(translate=True)
    guidance = fields.Text(translate=True)
    approval_required = fields.Boolean(default=True)
    prevent_self_approval = fields.Boolean(default=True)
    approver_id = fields.Many2one(
        'res.users',
        string='Default Approver',
        domain=[('share', '=', False)],
        help='Default user responsible for approving requests of this type.',
    )
    fulfillment_owner_id = fields.Many2one(
        'res.users',
        string='Default Fulfillment Owner',
        domain=[('share', '=', False)],
    )
    fulfillment_team = fields.Char(help='Human-readable team name for the initial fulfillment queue.')
    sla_hours = fields.Integer(
        string='SLA (hours)',
        default=48,
        required=True,
        help='Target time from submission to completion, measured in hours.',
    )
    request_count = fields.Integer(compute='_compute_request_count')

    _code_uniq = models.Constraint(
        'unique(code)',
        'The request type code must be unique.',
    )

    @api.depends()
    def _compute_request_count(self):
        Request = self.env['operations.request']
        counts = {
            request_type.id: count
            for request_type, count in Request._read_group(
                [('request_type_id', 'in', self.ids)],
                ['request_type_id'],
                ['__count'],
            )
        }
        for request_type in self:
            request_type.request_count = counts.get(request_type.id, 0)

    @api.constrains('sla_hours')
    def _check_sla_hours(self):
        for request_type in self:
            if request_type.sla_hours <= 0:
                raise ValidationError('The SLA must be greater than zero hours.')

    @api.constrains('approver_id', 'approval_required')
    def _check_approval_configuration(self):
        for request_type in self:
            if request_type.approval_required and not request_type.approver_id:
                raise ValidationError(
                    'An approver is required when approval is enabled for a request type.'
                )
