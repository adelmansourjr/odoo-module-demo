from odoo import api, fields, models


class OperationsRequestAttachmentSecurity(models.Model):
    """Expose the parent request for attachment record rules.

    Odoo attachments are polymorphic records. A stored parent relation gives
    record rules a safe, indexed relation to the request confidentiality and
    role policy without weakening access to attachments belonging to other
    Odoo models.
    """

    _inherit = 'ir.attachment'

    operations_request_id = fields.Many2one(
        'operations.request',
        string='Operations Request',
        store=True,
        index=True,
        readonly=True,
    )
    operations_fulfillment_ids = fields.Many2many(
        'operations.request.fulfillment',
        'operations_request_fulfillment_attachment_rel',
        'attachment_id', 'fulfillment_id',
        string='Operations Fulfillment Records',
        readonly=True,
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('res_model') == 'operations.request' and vals.get('res_id'):
                vals['operations_request_id'] = vals['res_id']
        return super().create(vals_list)

    def write(self, vals):
        result = super().write(vals)
        if {'res_model', 'res_id'}.intersection(vals):
            for attachment in self:
                parent_id = attachment.res_id if attachment.res_model == 'operations.request' else False
                attachment.sudo().write({'operations_request_id': parent_id})
        return result

    def _check_access(self, operation):
        result = super()._check_access(operation)
        if not result or operation not in ('read', 'write', 'unlink'):
            return result
        forbidden, error = result
        if not forbidden:
            return result
        delegation_model = self.env['operations.request.delegation'].sudo()
        still_forbidden = forbidden.filtered(lambda attachment: not (
            attachment.operations_request_id
            and delegation_model.find_for(
                attachment.operations_request_id.approver_id,
                attachment.operations_request_id,
            )
            and attachment.operations_request_id.state == 'pending_approval'
        ))
        return (still_forbidden, error) if still_forbidden else None


class OperationsRequestMessageSecurity(models.Model):
    """Apply request confidentiality to generic chatter messages."""

    _inherit = 'mail.message'

    operations_request_id = fields.Many2one(
        'operations.request',
        string='Operations Request',
        store=True,
        index=True,
        readonly=True,
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('model') == 'operations.request' and vals.get('res_id'):
                vals['operations_request_id'] = vals['res_id']
        return super().create(vals_list)

    def _check_access(self, operation):
        result = super()._check_access(operation)
        if not result or operation not in ('read', 'write', 'unlink'):
            return result
        forbidden, error = result
        if not forbidden:
            return result
        delegation_model = self.env['operations.request.delegation'].sudo()
        still_forbidden = forbidden.filtered(lambda message: not (
            message.operations_request_id
            and delegation_model.find_for(
                message.operations_request_id.approver_id,
                message.operations_request_id,
            )
            and message.operations_request_id.state == 'pending_approval'
        ))
        return (still_forbidden, error) if still_forbidden else None


class OperationsRequestAccessExtension(models.Model):
    """Allow a valid delegate to open the assigned request securely."""

    _inherit = 'operations.request'

    def _check_access(self, operation):
        result = super()._check_access(operation)
        if not result or operation not in ('read', 'write'):
            return result
        forbidden, error = result
        if not forbidden:
            return result
        delegation_model = self.env['operations.request.delegation'].sudo()
        still_forbidden = forbidden.filtered(lambda request: not (
            request.state == 'pending_approval'
            and delegation_model.find_for(request.approver_id, request)
        ))
        return (still_forbidden, error) if still_forbidden else None
