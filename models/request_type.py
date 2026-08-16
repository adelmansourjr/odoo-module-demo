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
    company_id = fields.Many2one(
        'res.company',
        required=True,
        default=lambda self: self.env.company,
        index=True,
        ondelete='restrict',
    )
    category = fields.Selection([
        ('finance', 'Finance'),
        ('it', 'IT'),
        ('hr', 'HR'),
        ('facilities', 'Facilities'),
        ('general', 'General Operations'),
    ], required=True, default='general')
    description = fields.Html(translate=True)
    guidance = fields.Text(translate=True)
    owner_id = fields.Many2one(
        'res.users',
        string='Request Type Owner',
        domain=[('share', '=', False)],
        help='Accountable owner for this request type and its policy configuration.',
    )
    approval_required = fields.Boolean(default=True)
    prevent_self_approval = fields.Boolean(default=True)
    approver_id = fields.Many2one(
        'res.users',
        string='Default Approver',
        domain=[('share', '=', False)],
        help='Default user responsible for approving requests of this type.',
    )
    workflow_id = fields.Many2one(
        'operations.request.workflow',
        string='Approval Workflow',
        domain="[('active', '=', True), ('company_id', '=', company_id)]",
        ondelete='restrict',
        check_company=True,
    )
    fulfillment_owner_id = fields.Many2one(
        'res.users',
        string='Default Fulfillment Owner',
        domain=[('share', '=', False)],
    )
    fulfillment_team_id = fields.Many2one(
        'operations.request.team',
        string='Default Fulfillment Team',
        check_company=True,
        ondelete='restrict',
    )
    fulfillment_team = fields.Char(
        string='Legacy Fulfillment Team Label',
        help='Backward-compatible human-readable label for the initial fulfillment queue.',
    )
    sla_hours = fields.Integer(
        string='Default SLA (hours)',
        default=48,
        required=True,
        help='Target time from submission to completion, measured in hours.',
    )
    first_decision_sla_hours = fields.Integer(
        string='First Decision SLA (hours)', default=8, required=True,
        help='Working hours from submission to the first approval decision.',
    )
    approval_sla_hours = fields.Integer(
        string='Approval SLA (hours)', default=24, required=True,
        help='Working hours from submission until the approval workflow is complete.',
    )
    fulfillment_sla_hours = fields.Integer(
        string='Fulfillment SLA (hours)', default=48, required=True,
        help='Working hours from approval until fulfillment is complete.',
    )
    sla_warning_hours = fields.Integer(
        string='SLA Warning (hours)', default=24, required=True,
        help='Warn this many working hours before the active SLA deadline.',
    )
    working_calendar_id = fields.Many2one(
        'resource.calendar', string='Working Calendar', check_company=True,
        ondelete='restrict',
    )
    attachment_required = fields.Boolean(
        string='Attachment Required',
        help='Require at least one attachment before a request can be submitted.',
    )
    requester_confirmation_required = fields.Boolean(
        string='Requester Confirmation Required',
        help='Require the requester to confirm completion before closure.',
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

    @api.constrains('sla_hours', 'first_decision_sla_hours', 'approval_sla_hours',
                    'fulfillment_sla_hours', 'sla_warning_hours')
    def _check_sla_hours(self):
        for request_type in self:
            if any(value <= 0 for value in (
                    request_type.sla_hours,
                    request_type.first_decision_sla_hours,
                    request_type.approval_sla_hours,
                    request_type.fulfillment_sla_hours)):
                raise ValidationError('The SLA must be greater than zero hours.')
            if request_type.sla_warning_hours < 0:
                raise ValidationError('The SLA warning threshold cannot be negative.')

    @api.constrains('approver_id', 'approval_required')
    def _check_approval_configuration(self):
        for request_type in self:
            if request_type.approval_required and not request_type.approver_id and not request_type.workflow_id:
                raise ValidationError(
                    'An approver or approval workflow is required when approval is enabled for a request type.'
                )
