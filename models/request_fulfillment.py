from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError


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
    request_name = fields.Char(related='request_id.name', string='Request Reference', readonly=True)
    request_title = fields.Char(related='request_id.title', string='Request Title', readonly=True)
    requester_id = fields.Many2one(related='request_id.requester_id', string='Requester', readonly=True)
    company_id = fields.Many2one(related='request_id.company_id', string='Company', readonly=True)
    request_priority = fields.Selection(related='request_id.priority', string='Priority', readonly=True)
    request_confidentiality = fields.Selection(related='request_id.confidentiality', string='Confidentiality', readonly=True)
    request_sla_status = fields.Selection(related='request_id.sla_status', string='SLA Status', readonly=True)
    request_due_date = fields.Datetime(related='request_id.due_date', string='SLA Due', readonly=True)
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

    @api.model_create_multi
    def create(self, vals_list):
        fulfillments = super().create(vals_list)
        fulfillments._refresh_attachment_security()
        return fulfillments

    def write(self, vals):
        protected = {'state', 'start_date', 'completion_date'}
        if protected.intersection(vals) and not self.env.context.get('fulfillment_transition'):
            if not self.env.user.has_group('operations_request_hub.group_request_admin'):
                raise UserError(_('Use the request workflow actions to change fulfillment state.'))
        result = super().write(vals)
        if 'evidence_attachment_ids' in vals:
            self._refresh_attachment_security()
        return result

    def _refresh_attachment_security(self):
        attachments = self.mapped('evidence_attachment_ids').sudo()
        if not attachments:
            return
        for attachment in attachments:
            fulfillment = self.env['operations.request.fulfillment'].sudo().search(
                [('evidence_attachment_ids', 'in', attachment.id)], limit=1,
            )
            request = fulfillment.request_id
            values = {'operations_request_id': request.id or False}
            # Evidence uploaded through the fulfillment widget has no
            # polymorphic document owner. Bind it to the request as well as
            # the fulfillment M2M so standard Odoo download/access flows and
            # the request confidentiality rules use the same parent.
            if request and not attachment.res_model and not attachment.res_id:
                values.update({'res_model': 'operations.request', 'res_id': request.id})
            attachment.write(values)

    def action_start_fulfillment(self):
        self.ensure_one()
        return self.request_id.action_start_fulfillment()

    def action_block(self):
        self.ensure_one()
        self.request_id.sudo().write({'block_reason': self.block_reason})
        return self.request_id.action_block()

    def action_unblock(self):
        self.ensure_one()
        return self.request_id.action_unblock()

    def action_mark_fulfilled(self):
        self.ensure_one()
        self.request_id.sudo().write({'completion_notes': self.completion_notes})
        return self.request_id.action_mark_fulfilled()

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
