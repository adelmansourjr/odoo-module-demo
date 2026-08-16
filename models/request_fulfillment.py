from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class OperationsRequestFulfillment(models.Model):
    _name = 'operations.request.fulfillment'
    _description = 'Operations Request Fulfillment'
    _inherit = ['mail.thread']
    _order = 'request_id, start_date desc, id desc'

    request_id = fields.Many2one(
        'operations.request',
        string='Request',
        required=True,
        index=True,
        ondelete='restrict',
    )
    fulfillment_team_id = fields.Many2one(
        'operations.request.team',
        string='Fulfillment Team',
        index=True,
        ondelete='restrict',
        check_company=True,
    )
    fulfillment_owner_id = fields.Many2one(
        'res.users',
        string='Fulfillment Owner',
        domain=[('share', '=', False)],
        index=True,
        ondelete='restrict',
    )
    start_date = fields.Datetime(readonly=True, copy=False)
    completion_date = fields.Datetime(readonly=True, copy=False)
    state = fields.Selection([
        ('planned', 'Planned'),
        ('in_progress', 'In Progress'),
        ('blocked', 'Blocked'),
        ('fulfilled', 'Fulfilled'),
        ('cancelled', 'Cancelled'),
    ], required=True, default='planned', tracking=True, index=True)
    block_reason = fields.Text(copy=False, tracking=True)
    completion_notes = fields.Text(copy=False)
    evidence_attachment_ids = fields.Many2many(
        'ir.attachment',
        'operations_request_fulfillment_attachment_rel',
        'fulfillment_id',
        'attachment_id',
        string='Evidence Attachments',
    )
    evidence_attachment_count = fields.Integer(
        compute='_compute_evidence_attachment_count',
        string='Evidence Count',
    )

    @api.depends('evidence_attachment_ids')
    def _compute_evidence_attachment_count(self):
        for fulfillment in self:
            fulfillment.evidence_attachment_count = len(fulfillment.evidence_attachment_ids)

    @api.constrains('state', 'block_reason')
    def _check_block_reason(self):
        for fulfillment in self:
            if fulfillment.state == 'blocked' and not fulfillment.block_reason:
                raise ValidationError(_('Blocked fulfillment work requires a reason.'))

    @api.constrains('state', 'completion_date')
    def _check_completion_date(self):
        for fulfillment in self:
            if fulfillment.state == 'fulfilled' and not fulfillment.completion_date:
                raise ValidationError(_('Fulfilled work requires a completion date.'))
