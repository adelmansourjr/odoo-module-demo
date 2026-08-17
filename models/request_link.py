from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError


class OperationsRequestLink(models.Model):
    """Explicit links to optional Odoo applications.

    The module does not depend on Purchase, HR, Helpdesk, or Maintenance.
    A Reference field lets an installed application be linked when available,
    while preserving a clean install when that application is absent.
    """

    _name = 'operations.request.link'
    _description = 'Operations Request Linked Odoo Record'
    _order = 'link_type, id'

    _REFERENCE_SELECTION = [
        ('hr.employee', 'Employee'),
        ('purchase.order', 'Purchase Order'),
        ('purchase.requisition', 'Purchase Request'),
        ('hr.expense', 'Expense'),
        ('helpdesk.ticket', 'Helpdesk Ticket'),
        ('maintenance.request', 'Maintenance Request'),
    ]

    request_id = fields.Many2one(
        'operations.request', required=True, index=True, ondelete='cascade',
    )
    link_type = fields.Selection([
        ('employee', 'Employee Context'),
        ('purchase', 'Purchase'),
        ('expense', 'Expense'),
        ('helpdesk', 'Helpdesk'),
        ('maintenance', 'Maintenance'),
    ], required=True, index=True)
    linked_record = fields.Reference(
        selection=_REFERENCE_SELECTION,
        string='Linked Odoo Record', required=True, index=True,
    )
    target_model = fields.Char(compute='_compute_target_metadata', readonly=True)
    target_res_id = fields.Integer(compute='_compute_target_metadata', readonly=True)
    target_name = fields.Char(compute='_compute_target_metadata', readonly=True)
    notes = fields.Text(copy=False)
    active = fields.Boolean(default=True)

    _request_type_uniq = models.Constraint(
        'unique(request_id, link_type)',
        'A request can have only one primary link for each integration type.',
    )

    @api.depends('linked_record')
    def _compute_target_metadata(self):
        for link in self:
            record = link.linked_record
            link.target_model = record._name if record else False
            link.target_res_id = record.id if record else 0
            link.target_name = record.display_name if record else False

    @api.constrains('link_type', 'linked_record')
    def _check_link_type(self):
        expected_models = {
            'employee': {'hr.employee'},
            'purchase': {'purchase.order', 'purchase.requisition'},
            'expense': {'hr.expense'},
            'helpdesk': {'helpdesk.ticket'},
            'maintenance': {'maintenance.request'},
        }
        for link in self:
            if link.linked_record and link.linked_record._name not in expected_models[link.link_type]:
                raise ValidationError(_(
                    'The selected Odoo record is not valid for the %s integration.'
                ) % dict(self._fields['link_type'].selection).get(link.link_type, link.link_type))

    @api.model
    def link_existing(self, request, link_type, record, notes=False):
        """Create or return the unique link for an existing Odoo record."""
        if not request or request._name != 'operations.request':
            raise ValidationError(_('A valid operations request is required.'))
        if not record or not record.exists():
            raise ValidationError(_('The linked Odoo record no longer exists.'))
        allowed_models = {
            'employee': {'hr.employee'},
            'purchase': {'purchase.order', 'purchase.requisition'},
            'expense': {'hr.expense'},
            'helpdesk': {'helpdesk.ticket'},
            'maintenance': {'maintenance.request'},
        }
        if record._name not in allowed_models.get(link_type, set()):
            raise ValidationError(_(
                'The selected Odoo record is not valid for the %s integration.'
            ) % dict(self._fields['link_type'].selection).get(link_type, link_type))
        existing = self.search([
            ('request_id', '=', request.id),
            ('link_type', '=', link_type),
        ], limit=1)
        if existing:
            if existing.linked_record != record:
                raise UserError(_(
                    'This request already has a different %s record linked.'
                ) % dict(self._fields['link_type'].selection).get(link_type, link_type))
            return existing
        return self.create({
            'request_id': request.id,
            'link_type': link_type,
            'linked_record': '%s,%s' % (record._name, record.id),
            'notes': notes or False,
        })

    @api.model
    def create_or_link(self, request, link_type, target_model, values=None,
                       record=None, notes=False):
        """Link an existing record or create one with explicit downstream values.

        Each optional application owns its required business fields. The hub
        therefore accepts caller-supplied values and never invents a vendor,
        employee, ticket category, or maintenance location.
        """
        allowed_models = {
            'employee': {'hr.employee'},
            'purchase': {'purchase.order', 'purchase.requisition'},
            'expense': {'hr.expense'},
            'helpdesk': {'helpdesk.ticket'},
            'maintenance': {'maintenance.request'},
        }
        if target_model not in allowed_models.get(link_type, set()):
            raise ValidationError(_('The target model is not allowed for this integration type.'))
        if record:
            if record._name != target_model:
                raise ValidationError(_('The existing record model does not match the requested target model.'))
            return self.link_existing(request, link_type, record, notes=notes)
        if target_model not in self.env.registry.models:
            raise UserError(_(
                'The optional Odoo application for %s is not installed.'
            ) % target_model)
        if not values:
            raise ValidationError(_(
                'Explicit values are required when creating an optional Odoo record.'
            ))
        created = self.env[target_model].create(values)
        return self.link_existing(request, link_type, created, notes=notes)
