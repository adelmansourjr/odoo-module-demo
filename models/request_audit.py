from odoo import api, fields, models, _
from odoo.exceptions import UserError


class OperationsRequestAuditEvent(models.Model):
    _name = 'operations.request.audit.event'
    _description = 'Operations Request Audit Event'
    _order = 'event_at, id'

    request_id = fields.Many2one(
        'operations.request',
        required=True,
        index=True,
        ondelete='restrict',
    )
    event_type = fields.Selection([
        ('created', 'Created'),
        ('submitted', 'Submitted'),
        ('approved', 'Approved'),
        ('auto_approved', 'Auto-Approved'),
        ('rejected', 'Rejected'),
        ('changes_requested', 'Changes Requested'),
        ('resubmitted', 'Resubmitted'),
        ('fulfillment_started', 'Fulfillment Started'),
        ('blocked', 'Blocked'),
        ('unblocked', 'Unblocked'),
        ('fulfilled', 'Fulfilled'),
        ('closed', 'Closed'),
        ('reopened', 'Reopened'),
        ('cancelled', 'Cancelled'),
        ('material_change', 'Material Change'),
        ('reapproval_required', 'Reapproval Required'),
        ('sla_escalated', 'SLA Escalated'),
    ], required=True, index=True)
    event_at = fields.Datetime(
        required=True,
        readonly=True,
        default=fields.Datetime.now,
        index=True,
        copy=False,
    )
    actor_id = fields.Many2one(
        'res.users',
        required=True,
        readonly=True,
        default=lambda self: self.env.user,
        index=True,
        ondelete='restrict',
    )
    source = fields.Selection([
        ('user', 'User'),
        ('system', 'System'),
        ('cron', 'Scheduled Job'),
        ('migration', 'Migration'),
    ], required=True, default='user', readonly=True)
    old_state = fields.Char(string='Previous State', readonly=True)
    new_state = fields.Char(string='New State', readonly=True)
    request_version = fields.Integer(readonly=True)
    workflow_step = fields.Char(readonly=True)
    reason = fields.Text(readonly=True, copy=False)
    field_name = fields.Char(readonly=True)
    old_value = fields.Text(readonly=True)
    new_value = fields.Text(readonly=True)
    event_key = fields.Char(readonly=True, index=True, copy=False)

    @api.ondelete(at_uninstall=False)
    def _prevent_deletion(self):
        raise UserError(_('Audit history is immutable and cannot be deleted.'))

    def write(self, vals):
        raise UserError(_('Audit history is immutable and cannot be edited.'))
