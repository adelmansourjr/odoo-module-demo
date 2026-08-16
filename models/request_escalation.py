from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class OperationsRequestEscalationRule(models.Model):
    _name = 'operations.request.escalation.rule'
    _description = 'Operations Request SLA Escalation Rule'
    _order = 'sequence, threshold_type, threshold_hours, id'

    name = fields.Char(required=True, translate=True)
    sequence = fields.Integer(default=10, required=True)
    active = fields.Boolean(default=True)
    company_id = fields.Many2one(
        'res.company', required=True, default=lambda self: self.env.company,
        ondelete='restrict', index=True,
    )
    request_type_id = fields.Many2one(
        'operations.request.type', string='Request Type', ondelete='restrict',
        check_company=True,
    )
    stage = fields.Selection([
        ('first_decision', 'First Decision'),
        ('approval', 'Approval'),
        ('fulfillment', 'Fulfillment'),
        ('completion', 'Completion'),
    ], required=True, default='completion')
    threshold_type = fields.Selection([
        ('before_deadline', 'Before Deadline'),
        ('after_breach', 'After Breach'),
    ], required=True, default='before_deadline')
    threshold_hours = fields.Integer(required=True, default=24)
    escalation_level = fields.Selection([
        ('owner', 'Responsible Owner'),
        ('owner_manager', 'Owner Manager'),
        ('department_manager', 'Department Manager'),
        ('operations_admin', 'Operations Administrator'),
    ], required=True, default='owner')

    @api.constrains('threshold_hours', 'sequence')
    def _check_positive_values(self):
        for rule in self:
            if rule.threshold_hours < 0:
                raise ValidationError(_('Escalation thresholds cannot be negative.'))
            if rule.sequence < 1:
                raise ValidationError(_('Escalation rule sequence must be positive.'))
