from odoo import api, fields, models, _
from odoo.exceptions import UserError


class OperationsRequestNotification(models.Model):
    """Idempotency ledger for workflow notifications.

    Notifications are deliberately tracked separately from audit events. Audit
    events describe what happened to a request; this model records whether a
    user-facing delivery was attempted, sent, or failed and allows a retry
    without creating duplicate deliveries for a completed event.
    """

    _name = 'operations.request.notification'
    _description = 'Operations Request Notification'
    _order = 'create_date desc, id desc'

    request_id = fields.Many2one(
        'operations.request', required=True, index=True, ondelete='cascade',
    )
    event_key = fields.Char(required=True, readonly=True, index=True, copy=False)
    event_type = fields.Char(required=True, readonly=True, copy=False)
    template_xmlid = fields.Char(readonly=True, copy=False)
    recipient_ids = fields.Many2many(
        'res.users', 'operations_request_notification_user_rel',
        'notification_id', 'user_id', string='Recipients', readonly=True,
    )
    state = fields.Selection([
        ('pending', 'Pending'),
        ('sent', 'Sent'),
        ('failed', 'Failed'),
    ], required=True, default='pending', readonly=True, copy=False)
    attempted_at = fields.Datetime(readonly=True, copy=False)
    sent_at = fields.Datetime(readonly=True, copy=False)
    error_message = fields.Text(readonly=True, copy=False)

    _event_key_uniq = models.Constraint(
        'unique(event_key)',
        'A workflow notification event can only be delivered once.',
    )

    @api.ondelete(at_uninstall=False)
    def _prevent_deletion(self):
        if not self.env.user.has_group('operations_request_hub.group_request_admin'):
            raise UserError(_('Only Operations Administrators can delete notification history.'))
