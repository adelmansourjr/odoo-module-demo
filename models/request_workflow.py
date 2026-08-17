from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class OperationsRequestWorkflow(models.Model):
    _name = 'operations.request.workflow'
    _description = 'Operations Request Approval Workflow'
    _order = 'name, version desc, id'

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True, index=True)
    version = fields.Integer(required=True, default=1)
    active = fields.Boolean(default=True)
    company_id = fields.Many2one(
        'res.company', required=True, default=lambda self: self.env.company,
        index=True, ondelete='restrict',
    )
    description = fields.Text(translate=True)
    step_ids = fields.One2many(
        'operations.request.workflow.step', 'workflow_id',
        string='Approval Steps', copy=True,
    )
    request_type_ids = fields.One2many(
        'operations.request.type', 'workflow_id', string='Request Types', readonly=True,
    )

    _code_version_uniq = models.Constraint(
        'unique(code, version, company_id)',
        'The workflow code and version must be unique within a company.',
    )

    @api.constrains('version')
    def _check_version(self):
        for workflow in self:
            if workflow.version < 1:
                raise ValidationError(_('Workflow versions must be positive.'))

    def _ordered_steps(self):
        self.ensure_one()
        return self.step_ids.sorted(key=lambda step: (step.sequence, step.id))


class OperationsRequestWorkflowStep(models.Model):
    _name = 'operations.request.workflow.step'
    _description = 'Operations Request Approval Workflow Step'
    _order = 'workflow_id, sequence, id'

    workflow_id = fields.Many2one(
        'operations.request.workflow', required=True, ondelete='cascade', index=True,
    )
    sequence = fields.Integer(default=10, required=True)
    name = fields.Char(required=True, translate=True)
    required = fields.Boolean(default=True)
    approval_mode = fields.Selection([
        ('sequential', 'Sequential'),
        ('parallel', 'Parallel'),
    ], required=True, default='sequential')
    completion_rule = fields.Selection([
        ('all', 'All Approvers'),
        ('any', 'Any Approver'),
        ('quorum', 'Quorum'),
    ], required=True, default='all')
    quorum = fields.Integer(default=1)
    approver_type = fields.Selection([
        ('fixed_user', 'Configured User(s)'),
        ('requester_manager', 'Requester Manager'),
        ('department_manager', 'Department Manager'),
        ('request_type_owner', 'Request Type Owner'),
        ('budget_owner', 'Budget Owner'),
        ('operations_admin', 'Operations Administrator'),
        ('request_type_approver', 'Request Type Approver'),
    ], required=True, default='fixed_user')
    fixed_approver_id = fields.Many2one(
        'res.users', string='Primary Approver', domain=[('share', '=', False)],
        ondelete='restrict',
    )
    fixed_approver_ids = fields.Many2many(
        'res.users', 'operations_request_workflow_step_user_rel',
        'step_id', 'user_id', string='Configured Approvers',
        domain=[('share', '=', False)],
    )

    @api.constrains('sequence', 'quorum', 'completion_rule', 'approver_type',
                    'fixed_approver_id', 'fixed_approver_ids')
    def _check_configuration(self):
        for step in self:
            if step.sequence < 1:
                raise ValidationError(_('Workflow step sequence must be positive.'))
            if step.completion_rule == 'quorum' and step.quorum < 1:
                raise ValidationError(_('A quorum step must require at least one approval.'))
            if step.approver_type == 'fixed_user' and not (step.fixed_approver_id or step.fixed_approver_ids):
                raise ValidationError(_('A configured-user step needs at least one approver.'))

    def resolve_approvers(self, request):
        self.ensure_one()
        users = self.env['res.users']
        if self.approver_type == 'fixed_user':
            users = self.fixed_approver_ids | self.fixed_approver_id
        elif self.approver_type == 'requester_manager':
            users = request.requester_manager_id
        elif self.approver_type == 'department_manager':
            users = request.department_manager_id
        elif self.approver_type == 'request_type_owner':
            users = request.request_type_id.owner_id
        elif self.approver_type == 'budget_owner':
            users = request.budget_owner_id
        elif self.approver_type == 'request_type_approver':
            users = request.request_type_id.approver_id
        elif self.approver_type == 'operations_admin':
            users = self.env['res.users'].search([
                ('groups_id', 'in', self.env.ref('operations_request_hub.group_request_admin').id),
                ('share', '=', False),
                ('company_ids', 'in', request.company_id.id),
            ], order='id')
        return users.filtered(lambda user: user.active and not user.share)
