from odoo import api, fields, models, _
from odoo.exceptions import UserError


class OperationsRequestApproval(models.Model):
    _name = 'operations.request.approval'
    _description = 'Operations Request Approval Decision'
    _order = 'request_id, request_version, approval_sequence, decision_at, id'

    request_id = fields.Many2one(
        'operations.request',
        string='Request',
        required=True,
        index=True,
        ondelete='restrict',
    )
    workflow_step = fields.Char(
        string='Workflow Step',
        required=True,
        default='Default Approval',
        copy=False,
    )
    workflow_step_id = fields.Many2one(
        'operations.request.workflow.step',
        string='Workflow Step Record',
        readonly=True,
        ondelete='restrict',
        index=True,
    )
    approver_id = fields.Many2one(
        'res.users',
        string='Accountable Approver',
        domain=[('share', '=', False)],
        index=True,
        ondelete='restrict',
        help='The user accountable for the approval step. This is separate from the user who acted.',
    )
    acting_user_id = fields.Many2one(
        'res.users',
        string='Acting User',
        required=True,
        readonly=True,
        index=True,
        ondelete='restrict',
        help='The user who actually recorded the decision, including a valid delegate.',
    )
    decision = fields.Selection([
        ('approved', 'Approved'),
        ('auto_approved', 'Auto-Approved'),
        ('rejected', 'Rejected'),
        ('changes_requested', 'Changes Requested'),
    ], required=True, readonly=True, index=True)
    decision_comment = fields.Text(readonly=True, copy=False)
    decision_at = fields.Datetime(
        string='Decision Time',
        required=True,
        readonly=True,
        default=fields.Datetime.now,
        copy=False,
        index=True,
    )
    approval_sequence = fields.Integer(
        string='Approval Sequence',
        required=True,
        default=10,
        readonly=True,
        copy=False,
    )
    request_version = fields.Integer(
        string='Request Version',
        required=True,
        default=1,
        readonly=True,
        copy=False,
    )

    @api.ondelete(at_uninstall=False)
    def _prevent_deletion(self):
        raise UserError(_('Approval history is immutable and cannot be deleted.'))

    def write(self, vals):
        raise UserError(_('Approval history is immutable and cannot be edited.'))
