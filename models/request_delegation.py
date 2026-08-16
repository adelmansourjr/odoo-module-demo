from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class OperationsRequestDelegation(models.Model):
    _name = 'operations.request.delegation'
    _description = 'Operations Request Approval Delegation'
    _order = 'valid_from desc, id desc'

    original_approver_id = fields.Many2one(
        'res.users', required=True, index=True, ondelete='restrict',
        domain=[('share', '=', False)],
    )
    delegate_id = fields.Many2one(
        'res.users', required=True, index=True, ondelete='restrict',
        domain=[('share', '=', False)],
    )
    scope = fields.Selection([
        ('global', 'All Requests'),
        ('request_type', 'Request Type'),
        ('workflow', 'Workflow'),
    ], required=True, default='global')
    request_type_id = fields.Many2one('operations.request.type', ondelete='restrict')
    workflow_id = fields.Many2one('operations.request.workflow', ondelete='restrict')
    valid_from = fields.Datetime(required=True, default=fields.Datetime.now, index=True)
    valid_until = fields.Datetime(required=True, index=True)
    reason = fields.Text(required=True)
    active = fields.Boolean(default=True)
    company_id = fields.Many2one(
        'res.company', required=True, default=lambda self: self.env.company,
        ondelete='restrict', index=True,
    )

    @api.constrains('original_approver_id', 'delegate_id', 'valid_from', 'valid_until',
                    'scope', 'request_type_id', 'workflow_id')
    def _check_delegation(self):
        for delegation in self:
            if delegation.original_approver_id == delegation.delegate_id:
                raise ValidationError(_('An approver cannot delegate to themselves.'))
            if delegation.valid_until <= delegation.valid_from:
                raise ValidationError(_('Delegation expiry must be after its start time.'))
            if delegation.scope == 'request_type' and not delegation.request_type_id:
                raise ValidationError(_('A request-type delegation needs a request type.'))
            if delegation.scope == 'workflow' and not delegation.workflow_id:
                raise ValidationError(_('A workflow delegation needs a workflow.'))

    def applies_to(self, request):
        self.ensure_one()
        return (
            self.company_id == request.company_id
            and (self.scope == 'global'
                 or (self.scope == 'request_type' and self.request_type_id == request.request_type_id)
                 or (self.scope == 'workflow' and self.workflow_id == request.workflow_id))
        )

    @api.model
    def find_for(self, approver, request):
        now = fields.Datetime.now()
        candidates = self.sudo().search([
            ('active', '=', True),
            ('original_approver_id', '=', approver.id),
            ('delegate_id', '!=', request.requester_id.id),
            ('company_id', '=', request.company_id.id),
            ('valid_from', '<=', now),
            ('valid_until', '>=', now),
        ], order='valid_from desc, id desc')
        return candidates.filtered(lambda delegation: delegation.applies_to(request))[:1]
