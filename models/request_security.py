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
        compute='_compute_operations_request_id',
        compute_sudo=True,
        store=True,
        index=True,
        readonly=True,
    )

    @api.depends('res_model', 'res_id')
    def _compute_operations_request_id(self):
        Request = self.env['operations.request'].sudo()
        for attachment in self:
            if attachment.res_model != 'operations.request' or not attachment.res_id:
                attachment.operations_request_id = False
                continue
            attachment.operations_request_id = Request.browse(attachment.res_id).exists()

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
        compute='_compute_operations_request_id',
        compute_sudo=True,
        store=True,
        index=True,
        readonly=True,
    )

    @api.depends('model', 'res_id')
    def _compute_operations_request_id(self):
        Request = self.env['operations.request'].sudo()
        for message in self:
            if message.model != 'operations.request' or not message.res_id:
                message.operations_request_id = False
                continue
            message.operations_request_id = Request.browse(message.res_id).exists()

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
