from datetime import timedelta
import logging
import re

from odoo import api, fields, models, _
from odoo.fields import Domain
from odoo.exceptions import AccessError, UserError, ValidationError


_logger = logging.getLogger(__name__)


class OperationsRequest(models.Model):
    _name = 'operations.request'
    _description = 'Operations Request'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'priority desc, create_date desc, id desc'

    DRAFT_STATES = ('draft', 'changes_requested', 'reopened')
    TERMINAL_STATES = ('rejected', 'cancelled', 'closed')
    MATERIAL_FIELDS = frozenset({
        'title', 'request_type_id', 'requester_id', 'department',
        'confidentiality', 'amount', 'requested_by_date', 'description',
        'business_justification', 'approval_comment',
    })
    ALLOWED_TRANSITIONS = {
        'draft': {'pending_approval', 'approved', 'cancelled'},
        'submitted': {'pending_approval', 'approved', 'rejected', 'cancelled'},
        'pending_approval': {'approved', 'rejected', 'changes_requested', 'cancelled'},
        'changes_requested': {'pending_approval', 'cancelled'},
        'approved': {'in_fulfillment', 'pending_approval', 'cancelled'},
        'in_fulfillment': {'blocked', 'fulfilled', 'pending_approval', 'cancelled'},
        'blocked': {'in_fulfillment', 'pending_approval', 'cancelled'},
        'fulfilled': {'closed', 'pending_approval'},
        'closed': {'reopened'},
        'reopened': {'pending_approval', 'cancelled'},
        'rejected': set(),
        'cancelled': set(),
    }

    name = fields.Char(
        string='Reference',
        required=True,
        readonly=True,
        copy=False,
        default='New',
        index=True,
        tracking=True,
    )
    title = fields.Char(required=True, tracking=True)
    request_type_id = fields.Many2one(
        'operations.request.type',
        string='Request Type',
        required=True,
        tracking=True,
        domain=[('active', '=', True)],
        ondelete='restrict',
        check_company=True,
    )
    requester_id = fields.Many2one(
        'res.users',
        string='Requester',
        required=True,
        default=lambda self: self.env.user,
        tracking=True,
        domain=[('share', '=', False)],
    )
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        required=True,
        default=lambda self: self.env.company,
        index=True,
        tracking=True,
    )
    department = fields.Char(string='Department', tracking=True)
    operational_team_id = fields.Many2one(
        'operations.request.team',
        string='Operational Team',
        tracking=True,
        ondelete='restrict',
        check_company=True,
    )
    confidentiality = fields.Selection([
        ('internal', 'Internal'),
        ('confidential', 'Confidential'),
        ('restricted', 'Restricted'),
    ], default='internal', required=True, tracking=True, index=True)
    priority = fields.Selection([
        ('0', 'Normal'),
        ('1', 'High'),
        ('2', 'Urgent'),
    ], default='0', required=True, tracking=True)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('pending_approval', 'Awaiting Approval'),
        ('changes_requested', 'Changes Requested'),
        ('approved', 'Approved'),
        ('in_fulfillment', 'In Fulfillment'),
        ('blocked', 'Blocked'),
        ('fulfilled', 'Fulfilled'),
        ('closed', 'Closed'),
        ('reopened', 'Reopened'),
        ('rejected', 'Rejected'),
        ('cancelled', 'Cancelled'),
    ], default='draft', required=True, tracking=True, index=True)
    description = fields.Html(string='Request Details', required=True)
    business_justification = fields.Text(required=True, tracking=True)
    amount = fields.Monetary(default=0.0, tracking=True)
    currency_id = fields.Many2one(
        'res.currency',
        related='company_id.currency_id',
        readonly=True,
    )
    requested_by_date = fields.Date(string='Required By', tracking=True)
    approver_id = fields.Many2one(
        'res.users',
        string='Current Approver',
        tracking=True,
        domain=[('share', '=', False)],
    )
    workflow_id = fields.Many2one(
        'operations.request.workflow', string='Approval Workflow', readonly=True,
        copy=False, ondelete='restrict', check_company=True,
    )
    workflow_version = fields.Integer(readonly=True, copy=False)
    current_workflow_step_id = fields.Many2one(
        'operations.request.workflow.step', string='Current Approval Step',
        readonly=True, copy=False, ondelete='restrict',
    )
    current_approval_sequence = fields.Integer(readonly=True, copy=False)
    pending_approver_ids = fields.Many2many(
        'res.users', 'operations_request_pending_approver_rel',
        'request_id', 'user_id', string='Pending Approvers', readonly=True,
        copy=False,
    )
    requester_manager_id = fields.Many2one('res.users', string='Requester Manager', domain=[('share', '=', False)])
    department_manager_id = fields.Many2one('res.users', string='Department Manager', domain=[('share', '=', False)])
    budget_owner_id = fields.Many2one('res.users', string='Budget Owner', domain=[('share', '=', False)])
    owner_manager_id = fields.Many2one('res.users', string='Owner Manager', domain=[('share', '=', False)])
    approval_scope = fields.Char(string='Approval Scope', readonly=True, copy=False)
    fulfillment_owner_id = fields.Many2one(
        'res.users',
        string='Fulfillment Owner',
        tracking=True,
        domain=[('share', '=', False)],
    )
    fulfillment_team_id = fields.Many2one(
        'operations.request.team',
        string='Fulfillment Team',
        tracking=True,
        ondelete='restrict',
        check_company=True,
    )
    fulfillment_team = fields.Char(string='Legacy Fulfillment Team Label')
    requester_confirmation_required = fields.Boolean(
        related='request_type_id.requester_confirmation_required',
        string='Requester Confirmation Required',
        readonly=True,
    )
    request_version = fields.Integer(
        string='Request Version',
        required=True,
        default=1,
        readonly=True,
        copy=False,
        tracking=True,
    )
    approval_comment = fields.Text(copy=False)
    approval_ids = fields.One2many(
        'operations.request.approval',
        'request_id',
        string='Approval History',
        readonly=True,
        copy=False,
    )
    audit_event_ids = fields.One2many(
        'operations.request.audit.event',
        'request_id',
        string='Audit Events',
        readonly=True,
        copy=False,
    )
    fulfillment_ids = fields.One2many(
        'operations.request.fulfillment',
        'request_id',
        string='Fulfillment Records',
        readonly=True,
        copy=False,
    )
    request_attachment_count = fields.Integer(
        compute='_compute_attachment_count',
        string='Request Attachment Count',
    )
    submitted_at = fields.Datetime(readonly=True, copy=False, tracking=True)
    approved_at = fields.Datetime(readonly=True, copy=False, tracking=True)
    fulfilled_at = fields.Datetime(readonly=True, copy=False, tracking=True)
    closed_at = fields.Datetime(readonly=True, copy=False, tracking=True)
    due_date = fields.Datetime(string='SLA Due', readonly=True, copy=False, tracking=True)
    first_decision_due_date = fields.Datetime(string='First Decision Due', readonly=True, copy=False, tracking=True)
    approval_due_date = fields.Datetime(string='Approval Due', readonly=True, copy=False, tracking=True)
    fulfillment_due_date = fields.Datetime(string='Fulfillment Due', readonly=True, copy=False, tracking=True)
    sla_warning_sent = fields.Boolean(readonly=True, copy=False)
    sla_breach_sent = fields.Boolean(readonly=True, copy=False)
    sla_escalation_level = fields.Integer(readonly=True, copy=False)
    last_sla_processed_at = fields.Datetime(readonly=True, copy=False)
    sla_status = fields.Selection([
        ('none', 'Not Started'),
        ('on_track', 'On Track'),
        ('at_risk', 'At Risk'),
        ('breached', 'Breached'),
        ('completed_on_time', 'Completed On Time'),
        ('completed_late', 'Completed Late'),
    ], compute='_compute_sla_status', search='_search_sla_status', string='SLA Status')
    age_days = fields.Float(compute='_compute_age_days', string='Age (days)')
    rejection_reason = fields.Text(copy=False, tracking=True)
    change_request_reason = fields.Text(copy=False, tracking=True)
    block_reason = fields.Text(copy=False, tracking=True)
    cancellation_reason = fields.Text(copy=False, tracking=True)
    completion_notes = fields.Text(copy=False, tracking=True)
    reapproval_required = fields.Boolean(readonly=True, copy=False, tracking=True)
    reapproval_reason = fields.Text(readonly=True, copy=False, tracking=True)
    active = fields.Boolean(default=True)
    notification_ids = fields.One2many(
        'operations.request.notification', 'request_id',
        string='Notification History', readonly=True, copy=False,
    )
    notification_count = fields.Integer(
        compute='_compute_notification_count', string='Notification Count',
    )
    integration_link_ids = fields.One2many(
        'operations.request.link', 'request_id',
        string='Linked Odoo Records', readonly=True, copy=False,
    )
    requester_employee_ref = fields.Reference(
        selection=[('hr.employee', 'Employee')],
        string='Requester Employee', readonly=True, copy=False,
    )
    requester_job_title = fields.Char(string='Requester Job Title', readonly=True, copy=False)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('operations.request') or 'New'
            vals.setdefault('requester_id', self.env.user.id)
            vals.setdefault('company_id', self.env.company.id)
            request_type = self.env['operations.request.type'].browse(vals.get('request_type_id'))
            if request_type.exists():
                if not request_type.active:
                    raise ValidationError(_('Archived request types cannot be selected for new requests.'))
                request_company = self.env['res.company'].browse(vals['company_id'])
                if request_type.company_id != request_company and not self.env.user.has_group('base.group_system'):
                    raise ValidationError(_('The request type must belong to the selected company.'))
                vals.setdefault('approver_id', request_type.approver_id.id)
                vals.setdefault('workflow_id', request_type.workflow_id.id)
                vals.setdefault('operational_team_id', request_type.fulfillment_team_id.id)
                vals.setdefault('fulfillment_owner_id', request_type.fulfillment_owner_id.id)
                vals.setdefault('fulfillment_team_id', request_type.fulfillment_team_id.id)
                vals.setdefault('fulfillment_team', request_type.fulfillment_team)
        requests = super().create(vals_list)
        for request in requests:
            request._refresh_employee_context()
            request._create_audit_event('created', source='system')
        return requests

    @api.depends('notification_ids')
    def _compute_notification_count(self):
        for request in self:
            request.notification_count = len(request.notification_ids)

    def write(self, vals):
        """Protect workflow-owned data and force reapproval for material edits."""
        material_fields = self.MATERIAL_FIELDS.intersection(vals)
        if material_fields and not self.env.context.get('allow_transition_write'):
            for request in self:
                if request.state not in self.DRAFT_STATES and not request._is_admin():
                    raise UserError(_(
                        'Request data cannot be edited after submission. '
                        'Return the request for changes before editing it.'
                    ))

        result = super().write(vals)
        if {'requester_id', 'company_id'}.intersection(vals):
            self._refresh_employee_context()
        if material_fields and not self.env.context.get('skip_material_reapproval'):
            self._handle_material_change(material_fields)
        return result

    def _refresh_employee_context(self):
        """Resolve optional HR data without requiring the HR module."""
        if 'hr.employee' not in self.env.registry.models:
            return False
        Employee = self.env['hr.employee'].sudo()
        for request in self:
            employee = Employee.search([
                ('user_id', '=', request.requester_id.id),
                '|', ('company_id', '=', False), ('company_id', '=', request.company_id.id),
            ], order='company_id desc, id', limit=1)
            if not employee:
                continue
            values = {
                'requester_employee_ref': 'hr.employee,%s' % employee.id,
                'requester_job_title': employee.job_title or employee.job_id.name or False,
            }
            if not request.department and employee.department_id:
                values['department'] = employee.department_id.name
            if employee.parent_id and employee.parent_id.user_id:
                values['requester_manager_id'] = employee.parent_id.user_id.id
            if employee.department_id and employee.department_id.manager_id and employee.department_id.manager_id.user_id:
                values['department_manager_id'] = employee.department_id.manager_id.user_id.id
            request.sudo().with_context(
                allow_transition_write=True, skip_material_reapproval=True,
            ).write(values)
            self.env['operations.request.link'].sudo().link_existing(
                request, 'employee', employee,
                notes=_('Resolved automatically from the requester user.'),
            )
        return True

    def link_existing_odoo_record(self, link_type, record, notes=False):
        self.ensure_one()
        if not self._is_admin() and not self._is_manager():
            raise AccessError(_('Only Operations Managers or Administrators can link downstream records.'))
        return self.env['operations.request.link'].sudo().link_existing(
            self, link_type, record, notes=notes,
        )

    @api.onchange('request_type_id')
    def _onchange_request_type_id(self):
        if self.request_type_id:
            self.approver_id = self.request_type_id.approver_id
            self.operational_team_id = self.request_type_id.fulfillment_team_id
            self.fulfillment_owner_id = self.request_type_id.fulfillment_owner_id
            self.fulfillment_team_id = self.request_type_id.fulfillment_team_id
            self.fulfillment_team = self.request_type_id.fulfillment_team
            self.workflow_id = self.request_type_id.workflow_id

    @api.depends('message_ids.attachment_ids')
    def _compute_attachment_count(self):
        Attachment = self.env['ir.attachment'].sudo()
        counts = {
            request_id: count
            for request_id, count in Attachment._read_group(
                [('res_model', '=', self._name), ('res_id', 'in', self.ids)],
                ['res_id'],
                ['__count'],
            )
        }
        for request in self:
            request.request_attachment_count = counts.get(request.id, 0)

    @api.depends('state', 'submitted_at', 'due_date', 'fulfilled_at', 'closed_at')
    def _compute_sla_status(self):
        now = fields.Datetime.now()
        for request in self:
            if not request.submitted_at or not request.due_date:
                request.sla_status = 'none'
                continue
            completion_date = request.closed_at or request.fulfilled_at
            if request.state in ('fulfilled', 'closed') and completion_date:
                request.sla_status = 'completed_on_time' if completion_date <= request.due_date else 'completed_late'
                continue
            if now > request.due_date:
                request.sla_status = 'breached'
            elif (request.due_date - now).total_seconds() <= 24 * 3600:
                request.sla_status = 'at_risk'
            else:
                request.sla_status = 'on_track'

    @api.model
    def _search_sla_status(self, operator, value):
        if operator not in ('=', 'in'):
            return Domain.FALSE
        values = [value] if operator == '=' else list(value)
        now = fields.Datetime.now()
        open_states = ['submitted', 'pending_approval', 'approved', 'in_fulfillment', 'blocked']
        domains = []
        for status in values:
            if status == 'none':
                domains.append(Domain.OR([
                    [('submitted_at', '=', False)],
                    [('due_date', '=', False)],
                ]))
            elif status == 'breached':
                domains.append(Domain.AND([[('state', 'in', open_states)], [('due_date', '<', now)] ]))
            elif status == 'at_risk':
                domains.append(Domain.AND([
                    [('state', 'in', open_states)],
                    [('due_date', '>=', now)],
                    [('due_date', '<=', fields.Datetime.to_string(fields.Datetime.to_datetime(now) + timedelta(hours=24)))],
                ]))
            elif status == 'on_track':
                domains.append(Domain.AND([
                    [('state', 'in', open_states)],
                    [('due_date', '>', fields.Datetime.to_string(fields.Datetime.to_datetime(now) + timedelta(hours=24)))],
                ]))
            elif status in ('completed_on_time', 'completed_late'):
                # Exact completion-vs-deadline comparison remains computed at
                # read time; this search domain narrows candidates without
                # using unsafe raw SQL.
                domains.append([('state', 'in', ['fulfilled', 'closed']), ('due_date', '!=', False)])
        return Domain.OR(domains) if domains else Domain.FALSE

    @api.depends('submitted_at', 'closed_at', 'fulfilled_at', 'state')
    def _compute_age_days(self):
        now = fields.Datetime.now()
        for request in self:
            if not request.submitted_at:
                request.age_days = 0.0
                continue
            end = request.closed_at or request.fulfilled_at or now
            request.age_days = max((end - request.submitted_at).total_seconds() / 86400, 0.0)

    @api.constrains('request_type_id', 'company_id')
    def _check_request_type_company_and_activity(self):
        for request in self:
            if request.request_type_id.company_id != request.company_id:
                raise ValidationError(_('The request type and request company must match.'))
            if request.state in self.DRAFT_STATES and not request.request_type_id.active:
                raise ValidationError(_('Archived request types cannot be selected for new requests.'))

    @api.constrains('title', 'description', 'business_justification')
    def _check_required_content(self):
        for request in self:
            description = re.sub(r'<[^>]*>', '', request.description or '').strip()
            if not request.title or not description or not request.business_justification:
                raise ValidationError(_('Title, request details, and business justification are required.'))

    @api.constrains('amount')
    def _check_amount(self):
        for request in self:
            if request.amount < 0:
                raise ValidationError('The request amount cannot be negative.')

    @api.constrains('requested_by_date')
    def _check_requested_by_date(self):
        today = fields.Date.context_today(self)
        for request in self:
            if request.requested_by_date and request.requested_by_date < today and request.state in self.DRAFT_STATES:
                raise ValidationError('The required-by date cannot be in the past for a draft request.')

    def _attachment_count(self):
        self.ensure_one()
        return self.env['ir.attachment'].sudo().search_count([
            ('res_model', '=', self._name),
            ('res_id', '=', self.id),
        ])

    def _plan_sla_deadline(self, start, hours):
        self.ensure_one()
        calendar = self.request_type_id.working_calendar_id
        if calendar:
            planned = calendar.plan_hours(hours, fields.Datetime.to_datetime(start), compute_leaves=True)
            if planned:
                return fields.Datetime.to_string(planned)
        return fields.Datetime.to_string(fields.Datetime.to_datetime(start) + timedelta(hours=hours))

    def _get_sla_dates(self, start):
        self.ensure_one()
        request_type = self.request_type_id
        return {
            'first_decision_due_date': self._plan_sla_deadline(start, request_type.first_decision_sla_hours),
            'approval_due_date': self._plan_sla_deadline(start, request_type.approval_sla_hours),
            'fulfillment_due_date': self._plan_sla_deadline(start, request_type.fulfillment_sla_hours),
            'due_date': self._plan_sla_deadline(start, request_type.sla_hours),
        }

    def _sla_stage_deadline(self):
        self.ensure_one()
        if self.state == 'submitted':
            return 'first_decision', self.first_decision_due_date or self.due_date
        if self.state == 'pending_approval':
            return 'approval', self.approval_due_date or self.due_date
        if self.state in ('approved', 'in_fulfillment', 'blocked'):
            return 'fulfillment', self.fulfillment_due_date or self.due_date
        return 'completion', self.due_date

    def _sla_recipients(self):
        self.ensure_one()
        if self.state in ('submitted', 'pending_approval'):
            recipients = self.pending_approver_ids or self.approver_id
        else:
            recipients = self.fulfillment_owner_id or self.request_type_id.owner_id
        return recipients.filtered(lambda user: user.active and not user.share)

    def _escalation_recipient(self, level):
        self.ensure_one()
        if level == 'owner':
            return self.fulfillment_owner_id or self.approver_id or self.request_type_id.owner_id
        if level == 'owner_manager':
            return self.owner_manager_id
        if level == 'department_manager':
            return self.department_manager_id
        if level == 'operations_admin':
            return self.env['res.users'].search([
                ('groups_id', 'in', self.env.ref('operations_request_hub.group_request_admin').id),
                ('share', '=', False),
                ('company_ids', 'in', self.company_id.id),
            ], order='id', limit=1)
        return self.env['res.users']

    def _schedule_sla_event(self, event_key, summary, reason, recipients):
        self.ensure_one()
        Audit = self.env['operations.request.audit.event'].sudo()
        if Audit.search_count([('event_key', '=', event_key)]):
            return False
        recipients = recipients.filtered(lambda user: user.active and not user.share)
        for recipient in recipients:
            self.sudo().activity_schedule(
                act_type_xmlid='mail.mail_activity_data_todo',
                date_deadline=fields.Date.context_today(self),
                summary=summary,
                note=reason,
                user_id=recipient.id,
            )
        self._create_audit_event(
            'sla_escalated', source='cron', reason=reason,
            event_key=event_key, new_state=self.state,
        )
        notification_type = 'sla_breached' if ':breach:' in event_key or ':rule:' in event_key else 'sla_warning'
        self._notify_event(notification_type, event_key='mail:%s' % event_key, recipients=recipients)
        return True

    def _process_sla(self, now=False):
        self.ensure_one()
        now = now or fields.Datetime.now()
        stage, deadline = self._sla_stage_deadline()
        if not deadline or self.state in self.TERMINAL_STATES:
            return
        now_dt = fields.Datetime.to_datetime(now)
        deadline_dt = fields.Datetime.to_datetime(deadline)
        warning_hours = self.request_type_id.sla_warning_hours
        warning_deadline = deadline_dt - timedelta(hours=warning_hours)
        version_key = self.request_version
        recipients = self._sla_recipients()
        if now_dt >= deadline_dt:
            self._schedule_sla_event(
                'sla:breach:%s:%s:%s' % (self.id, version_key, stage),
                _('SLA breached: %s') % self.display_name,
                _('The %s SLA deadline was missed.') % stage,
                recipients,
            )
            self.sudo().write({'sla_breach_sent': True})
        elif now_dt >= warning_deadline:
            self._schedule_sla_event(
                'sla:warning:%s:%s:%s' % (self.id, version_key, stage),
                _('SLA warning: %s') % self.display_name,
                _('The %s SLA deadline is approaching.') % stage,
                recipients,
            )
            self.sudo().write({'sla_warning_sent': True})

        rules = self.env['operations.request.escalation.rule'].sudo().search([
            ('active', '=', True),
            ('company_id', '=', self.company_id.id),
            ('stage', '=', stage),
            '|', ('request_type_id', '=', False), ('request_type_id', '=', self.request_type_id.id),
        ], order='sequence, id')
        for rule in rules:
            threshold = timedelta(hours=rule.threshold_hours)
            if rule.threshold_type == 'before_deadline':
                triggered = now_dt < deadline_dt and now_dt >= deadline_dt - threshold
            else:
                triggered = now_dt >= deadline_dt + threshold
            if not triggered:
                continue
            recipient = self._escalation_recipient(rule.escalation_level)
            self._schedule_sla_event(
                'sla:rule:%s:%s:%s:%s' % (self.id, version_key, rule.id, stage),
                _('SLA escalation: %s') % self.display_name,
                _('Escalation rule "%s" triggered for the %s SLA.') % (rule.name, stage),
                recipient,
            )
            self.sudo().write({'sla_escalation_level': max(self.sla_escalation_level, rule.sequence)})
        self.sudo().write({'last_sla_processed_at': now})

    @api.model
    def cron_process_slas(self):
        requests = self.sudo().search([
            ('submitted_at', '!=', False),
            ('state', 'not in', list(self.TERMINAL_STATES)),
        ])
        now = fields.Datetime.now()
        for request in requests:
            request._process_sla(now=now)
        return True

    def _is_admin(self):
        return self.env.user.has_group('operations_request_hub.group_request_admin')

    def _is_manager(self):
        return self.env.user.has_group('operations_request_hub.group_request_manager')

    def _ensure_single(self):
        self.ensure_one()
        if not self.active:
            raise UserError(_('Archived requests cannot be changed.'))

    _NOTIFICATION_TEMPLATES = {
        'submitted': 'operations_request_hub.mail_template_request_submitted',
        'approval_required': 'operations_request_hub.mail_template_request_approval_required',
        'approved': 'operations_request_hub.mail_template_request_approved',
        'rejected': 'operations_request_hub.mail_template_request_rejected',
        'changes_requested': 'operations_request_hub.mail_template_request_changes_requested',
        'resubmitted': 'operations_request_hub.mail_template_request_resubmitted',
        'fulfillment_assigned': 'operations_request_hub.mail_template_request_fulfillment_assigned',
        'sla_warning': 'operations_request_hub.mail_template_request_sla_warning',
        'sla_breached': 'operations_request_hub.mail_template_request_sla_breached',
        'fulfilled': 'operations_request_hub.mail_template_request_fulfilled',
        'closed': 'operations_request_hub.mail_template_request_closed',
    }

    def _notification_recipients(self, event_type):
        self.ensure_one()
        recipients = self.env['res.users']
        if event_type in ('submitted', 'rejected', 'changes_requested', 'resubmitted', 'fulfilled', 'closed'):
            recipients |= self.requester_id
        if event_type in ('approval_required',):
            recipients |= self.pending_approver_ids or self.approver_id
        elif event_type in ('approved', 'fulfillment_assigned'):
            recipients |= self.fulfillment_owner_id or self.request_type_id.owner_id
        elif event_type in ('sla_warning', 'sla_breached'):
            recipients |= self._sla_recipients()
        return recipients.filtered(lambda user: user.active and not user.share)

    def _notify_event(self, event_type, event_key=None, recipients=None):
        """Queue one safe, idempotent notification for this request event.

        Email rendering/delivery is isolated in a savepoint. A mail server
        problem therefore records a failed notification without rolling back
        the already-valid workflow transaction.
        """
        self.ensure_one()
        request = self.sudo()
        template_xmlid = self._NOTIFICATION_TEMPLATES.get(event_type)
        if not template_xmlid:
            return False
        recipients = (recipients or request._notification_recipients(event_type)).filtered(
            lambda user: user.active and not user.share and user.partner_id
        )
        if not recipients:
            return False
        event_key = event_key or 'notification:%s:%s:%s:%s' % (
            request.id, request.request_version, event_type, request.current_approval_sequence or 0,
        )
        Notification = self.env['operations.request.notification'].sudo()
        existing = Notification.search([('event_key', '=', event_key)], limit=1)
        if existing and existing.state == 'sent':
            return False
        if existing:
            notification = existing
            notification.write({'recipient_ids': [(6, 0, recipients.ids)], 'state': 'pending', 'error_message': False})
        else:
            notification = Notification.create({
                'request_id': request.id,
                'event_key': event_key,
                'event_type': event_type,
                'template_xmlid': template_xmlid,
                'recipient_ids': [(6, 0, recipients.ids)],
            })
        try:
            with self.env.cr.savepoint():
                template = self.env.ref(template_xmlid, raise_if_not_found=False)
                if not template:
                    raise UserError(_('Notification template %s is not installed.') % template_xmlid)
                template.sudo().send_mail(
                    request.id,
                    force_send=False,
                    raise_exception=True,
                    email_values={'recipient_ids': [(6, 0, recipients.mapped('partner_id').ids)]},
                )
            notification.write({
                'state': 'sent',
                'attempted_at': fields.Datetime.now(),
                'sent_at': fields.Datetime.now(),
                'error_message': False,
            })
            return True
        except Exception as error:  # notification failures must not block workflow actions
            _logger.exception('Operations request notification failed for %s (%s)', self.display_name, event_type)
            notification.write({
                'state': 'failed',
                'attempted_at': fields.Datetime.now(),
                'error_message': str(error),
            })
            return False

    def _clear_action_activities(self):
        self.ensure_one()
        self.env['mail.activity'].sudo().search([
            ('res_model', '=', self._name),
            ('res_id', '=', self.id),
            ('summary', 'in', [
                'Approval required', 'Clarification required',
                'Fulfillment required', 'Requester confirmation required',
            ]),
        ]).unlink()

    def _schedule_action_activity(self):
        self.ensure_one()
        request = self.sudo()
        request._clear_action_activities()
        if request.state == 'pending_approval':
            users = request.pending_approver_ids or request.approver_id
            summary = _('Approval required')
            note = _('Review the request and approve, reject, or request changes.')
        elif request.state == 'changes_requested':
            users = request.requester_id
            summary = _('Clarification required')
            note = _('Update the request using the reviewer feedback and resubmit it.')
        elif request.state == 'approved':
            users = request.fulfillment_owner_id or request.request_type_id.owner_id
            summary = _('Fulfillment required')
            note = _('Start and complete the approved operational work.')
        elif request.state == 'fulfilled':
            users = request.requester_id
            summary = _('Requester confirmation required')
            note = _('Review the completed work and close the request.')
        else:
            return False
        users = users.filtered(lambda user: user.active and not user.share)
        for user in users:
            if not request.env['mail.activity'].sudo().search_count([
                ('res_model', '=', request._name), ('res_id', '=', request.id),
                ('user_id', '=', user.id), ('summary', '=', summary),
            ]):
                request.activity_schedule(
                    act_type_xmlid='mail.mail_activity_data_todo',
                    date_deadline=fields.Date.context_today(self),
                    summary=summary,
                    note=note,
                    user_id=user.id,
                )
        return True

    def _post_transition(self, message):
        # Transition authorization is explicit in each action. Chatter
        # creation is performed with elevated technical rights so a valid
        # delegate can leave the same auditable notification as the original
        # approver.
        self.sudo().message_post(body=message)

    def _create_audit_event(self, event_type, source='user', old_state=False,
                            new_state=False, reason=False, field_name=False,
                            old_value=False, new_value=False, workflow_step=False,
                            event_key=False):
        self.ensure_one()
        return self.env['operations.request.audit.event'].sudo().create({
            'request_id': self.id,
            'event_type': event_type,
            'actor_id': self.env.user.id,
            'source': source,
            'old_state': old_state or False,
            'new_state': new_state or False,
            'request_version': self.request_version,
            'workflow_step': workflow_step or False,
            'reason': reason or False,
            'field_name': field_name or False,
            'old_value': old_value or False,
            'new_value': new_value or False,
            'event_key': event_key or False,
        })

    def _transition(self, new_state, values=None, event_type='state_changed',
                    message=False, reason=False):
        self.ensure_one()
        if new_state not in self.ALLOWED_TRANSITIONS.get(self.state, set()):
            raise UserError(_(
                'Invalid request transition: %s → %s.'
            ) % (dict(self._fields['state'].selection).get(self.state, self.state),
                 dict(self._fields['state'].selection).get(new_state, new_state)))
        old_state = self.state
        write_values = dict(values or {})
        write_values['state'] = new_state
        # Action methods perform the business authorization checks above. The
        # actual state write also needs to work for a valid delegate who may
        # not have the ordinary approver ACL.
        self.sudo().with_context(allow_transition_write=True).write(write_values)
        self._create_audit_event(
            event_type,
            old_state=old_state,
            new_state=new_state,
            reason=reason,
        )
        if message:
            self._post_transition(message)
        self._schedule_action_activity()
        self._notify_event(event_type)
        if new_state == 'pending_approval':
            self._notify_event('approval_required')
        elif new_state == 'approved':
            self._notify_event('fulfillment_assigned')
        return True

    def _handle_material_change(self, material_fields):
        for request in self:
            if request.state in self.DRAFT_STATES or not request.request_type_id.approval_required:
                continue
            if request.state not in ('approved', 'in_fulfillment', 'blocked', 'fulfilled', 'closed'):
                continue
            old_state = request.state
            request.request_version += 1
            request.sudo().with_context(
                allow_transition_write=True,
                skip_material_reapproval=True,
            ).write({
                'state': 'pending_approval',
                'approved_at': False,
                'reapproval_required': True,
                'reapproval_reason': _('Material fields changed: %s') % ', '.join(sorted(material_fields)),
            })
            if old_state in ('in_fulfillment', 'blocked'):
                request.fulfillment_ids.filtered(
                    lambda fulfillment: fulfillment.state not in ('fulfilled', 'cancelled')
                ).sudo().write({
                    'state': 'cancelled',
                    'block_reason': _('Suspended for reapproval after a material request change.'),
                })
            for field_name in sorted(material_fields):
                request._create_audit_event(
                    'material_change',
                    old_state=old_state,
                    new_state='pending_approval',
                    field_name=field_name,
                    reason=_('Material change requires a new approval decision.'),
                )
            request._create_audit_event(
                'reapproval_required',
                old_state=old_state,
                new_state='pending_approval',
                reason=request.reapproval_reason,
            )
            request._post_transition(_(
                'Material request data changed. Previous approval is invalidated and reapproval is required.'
            ))

    def _create_approval_record(self, decision, comment=False):
        self.ensure_one()
        accountable_approver = self._approval_accountable_user()
        step = self.current_workflow_step_id
        return self.env['operations.request.approval'].sudo().create({
            'request_id': self.id,
            'workflow_step': step.name if step else 'Default Approval',
            'workflow_step_id': step.id if step else False,
            'approver_id': accountable_approver.id,
            'acting_user_id': self.env.user.id,
            'decision': decision,
            'decision_comment': comment or False,
            'decision_at': fields.Datetime.now(),
            'approval_sequence': self.current_approval_sequence or 10,
            'request_version': self.request_version,
        })

    def _approval_accountable_user(self):
        self.ensure_one()
        pending = self.pending_approver_ids
        if pending:
            if self.env.user in pending:
                return self.env.user
            delegation_model = self.env['operations.request.delegation']
            for approver in pending:
                if delegation_model.find_for(approver, self).delegate_id == self.env.user:
                    return approver
        return self.approver_id or self.request_type_id.owner_id or self.env.user

    def _is_authorized_approver(self):
        self.ensure_one()
        if self._is_admin():
            return True
        if self.env.user in self.pending_approver_ids or self.approver_id == self.env.user:
            return True
        return bool(self.env['operations.request.delegation'].find_for(self.approver_id, self))

    def _workflow_steps(self):
        return self.workflow_id._ordered_steps() if self.workflow_id else self.env['operations.request.workflow.step']

    def _initialize_workflow_approval(self):
        self.ensure_one()
        workflow = self.workflow_id
        if not workflow or not workflow.active:
            raise ValidationError(_('The configured approval workflow is not active.'))
        steps = workflow._ordered_steps()
        for step in steps:
            approvers = step.resolve_approvers(self)
            if not approvers:
                if step.required:
                    raise ValidationError(_('No approver could be resolved for workflow step "%s".') % step.name)
                continue
            if self.request_type_id.prevent_self_approval and self.requester_id in approvers:
                raise ValidationError(_('Self-approval is not allowed for workflow step "%s".') % step.name)
            pending = approvers if step.approval_mode == 'parallel' else approvers[:1]
            self.sudo().with_context(allow_transition_write=True).write({
                'workflow_version': workflow.version,
                'current_workflow_step_id': step.id,
                'current_approval_sequence': step.sequence,
                'approval_scope': step.name,
                'pending_approver_ids': [(6, 0, pending.ids)],
                'approver_id': pending[0].id,
            })
            return step
        raise ValidationError(_('The approval workflow has no resolvable required steps.'))

    def _advance_workflow_after_approval(self):
        self.ensure_one()
        step = self.current_workflow_step_id
        if not step:
            return False
        approvals = self.approval_ids.filtered(
            lambda approval: approval.request_version == self.request_version
            and approval.workflow_step_id == step
            and approval.decision == 'approved'
        )
        approvers = step.resolve_approvers(self)
        approved_ids = set(approvals.mapped('approver_id').ids)
        if step.completion_rule == 'all' and not set(approvers.ids).issubset(approved_ids):
            remaining = approvers - approvals.mapped('approver_id')
            self.sudo().with_context(allow_transition_write=True).write({
                'pending_approver_ids': [(6, 0, remaining.ids)],
                'approver_id': remaining[:1].id if remaining else False,
            })
            return False
        if step.completion_rule == 'any' and not approved_ids:
            return False
        if step.completion_rule == 'quorum' and len(approved_ids) < step.quorum:
            remaining = approvers - approvals.mapped('approver_id')
            self.sudo().with_context(allow_transition_write=True).write({
                'pending_approver_ids': [(6, 0, remaining.ids)],
                'approver_id': remaining[:1].id if remaining else False,
            })
            return False
        steps = self._workflow_steps()
        next_steps = steps.filtered(lambda candidate: candidate.sequence > step.sequence)
        for next_step in next_steps:
            next_approvers = next_step.resolve_approvers(self)
            if not next_approvers:
                if next_step.required:
                    raise ValidationError(_('No approver could be resolved for workflow step "%s".') % next_step.name)
                continue
            pending = next_approvers if next_step.approval_mode == 'parallel' else next_approvers[:1]
            self.sudo().with_context(allow_transition_write=True).write({
                'current_workflow_step_id': next_step.id,
                'current_approval_sequence': next_step.sequence,
                'approval_scope': next_step.name,
                'pending_approver_ids': [(6, 0, pending.ids)],
                'approver_id': pending[0].id,
            })
            self._post_transition(_('Approval step completed. Next step: %s.') % next_step.name)
            return True
        return self._transition(
            'approved',
            {
                'approved_at': fields.Datetime.now(),
                'fulfillment_owner_id': self.fulfillment_owner_id.id or self.env.user.id,
                'pending_approver_ids': [(5, 0, 0)],
                'approver_id': False,
                'current_workflow_step_id': False,
                'approval_scope': False,
                'reapproval_required': False,
                'reapproval_reason': False,
            },
            event_type='approved',
            message=_('All approval workflow steps completed.'),
        )

    def _get_or_create_fulfillment(self):
        self.ensure_one()
        fulfillment = self.fulfillment_ids.filtered(
            lambda record: record.state not in ('fulfilled', 'cancelled')
        )[:1]
        if fulfillment:
            return fulfillment
        return self.env['operations.request.fulfillment'].sudo().create({
            'request_id': self.id,
            'fulfillment_team_id': self.fulfillment_team_id.id,
            'fulfillment_owner_id': self.fulfillment_owner_id.id,
            'state': 'planned',
        })

    def action_submit(self):
        for request in self:
            request._ensure_single()
            if request.state not in self.DRAFT_STATES:
                raise UserError(_('Only draft or returned requests can be submitted.'))
            if not request.description or not request.business_justification:
                raise ValidationError(_('Request details and business justification are required before submission.'))
            request_type = request.request_type_id
            if not request_type.active:
                raise ValidationError(_('Archived request types cannot be submitted.'))
            if request_type.attachment_required and not request._attachment_count():
                raise ValidationError(_('At least one attachment is required for this request type.'))
            if not request.fulfillment_owner_id and not request.fulfillment_team_id and not request.fulfillment_team:
                raise ValidationError(_('A fulfillment owner or team is required before submission.'))
            now = fields.Datetime.now()
            values = {
                'submitted_at': now,
                'change_request_reason': False,
            }
            values.update(request._get_sla_dates(now))
            if request_type.approval_required:
                if request.workflow_id:
                    request._initialize_workflow_approval()
                else:
                    if not request.approver_id:
                        raise ValidationError(_('No approver is configured for this request type.'))
                    if request_type.prevent_self_approval and request.approver_id == request.requester_id:
                        raise ValidationError(_('Self-approval is not allowed for this request.'))
                values['state'] = 'pending_approval'
                request._transition(
                    'pending_approval',
                    values,
                    event_type='submitted',
                    message=_('Request submitted and routed to %s.') % request.approver_id.name,
                )
            else:
                values.update({
                    'state': 'approved',
                    'approved_at': now,
                    'fulfillment_owner_id': request.fulfillment_owner_id.id or self.env.user.id,
                    'fulfillment_due_date': request._plan_sla_deadline(now, request_type.fulfillment_sla_hours),
                })
                request._transition(
                    'approved',
                    values,
                    event_type='auto_approved',
                    message=_('Request submitted and auto-approved because no approval is required.'),
                )
                request._create_approval_record('auto_approved', _('Automatically approved because no approval is required.'))
        return True

    def action_approve(self):
        for request in self:
            request._ensure_single()
            if request.state != 'pending_approval':
                raise UserError(_('Only requests awaiting approval can be approved.'))
            if not request._is_authorized_approver():
                raise AccessError(_('You are not the current approver for this request.'))
            if request.request_type_id.prevent_self_approval and request.requester_id == self.env.user:
                raise ValidationError(_('Self-approval is not allowed for this request.'))
            accountable = request._approval_accountable_user()
            if request.approval_ids.filtered(lambda approval:
                    approval.request_version == request.request_version
                    and approval.approver_id == accountable
                    and approval.workflow_step_id == request.current_workflow_step_id
                    and approval.decision == 'approved'):
                raise UserError(_('You have already approved the current workflow step.'))
            request._create_approval_record('approved', request.approval_comment)
            if request.workflow_id:
                if not request._advance_workflow_after_approval():
                    request._create_audit_event(
                        'approved', old_state=request.state, new_state=request.state,
                        reason=request.approval_comment,
                        workflow_step=request.approval_scope,
                    )
                    request._post_transition(_('Approval recorded by %s.') % self.env.user.name)
            else:
                request._transition(
                    'approved',
                    {
                        'approved_at': fields.Datetime.now(),
                        'fulfillment_owner_id': request.fulfillment_owner_id.id or self.env.user.id,
                        'fulfillment_due_date': request._plan_sla_deadline(fields.Datetime.now(), request.request_type_id.fulfillment_sla_hours),
                        'reapproval_required': False,
                        'reapproval_reason': False,
                    },
                    event_type='approved',
                    message=_('Request approved by %s.') % self.env.user.name,
                    reason=request.approval_comment,
                )
        return True

    def action_reject(self):
        for request in self:
            request._ensure_single()
            if request.state not in ('submitted', 'pending_approval'):
                raise UserError(_('Only submitted requests can be rejected.'))
            if not request._is_authorized_approver():
                raise AccessError(_('You are not authorized to reject this request.'))
            if not request.rejection_reason:
                raise ValidationError(_('A rejection reason is required.'))
            request._transition(
                'rejected',
                event_type='rejected',
                message=_('Request rejected by %s: %s') % (self.env.user.name, request.rejection_reason),
                reason=request.rejection_reason,
            )
            request._create_approval_record('rejected', request.rejection_reason)
        return True

    def action_request_changes(self):
        for request in self:
            request._ensure_single()
            if request.state != 'pending_approval':
                raise UserError(_('Only requests awaiting approval can be returned for changes.'))
            if not request._is_authorized_approver():
                raise AccessError(_('You are not authorized to request changes on this request.'))
            if not request.change_request_reason:
                raise ValidationError(_('A reason is required when requesting changes.'))
            request._transition(
                'changes_requested',
                event_type='changes_requested',
                message=_('Changes requested by %s: %s') % (self.env.user.name, request.change_request_reason),
                reason=request.change_request_reason,
            )
            request._create_approval_record('changes_requested', request.change_request_reason)
        return True

    def action_resubmit(self):
        for request in self:
            request._ensure_single()
            if request.state not in ('changes_requested', 'reopened'):
                raise UserError(_('Only requests with requested changes can be resubmitted.'))
            if request.workflow_id:
                request._initialize_workflow_approval()
            request._transition(
                'pending_approval',
                {
                    'change_request_reason': False,
                    'request_version': request.request_version + 1,
                },
                event_type='resubmitted',
                message=_('Request resubmitted for approval.'),
            )
        return True

    def action_start_fulfillment(self):
        for request in self:
            request._ensure_single()
            if request.state != 'approved':
                raise UserError(_('Only approved requests can enter fulfillment.'))
            if not (request.fulfillment_owner_id == self.env.user or request._is_manager() or request._is_admin()):
                raise AccessError(_('You are not authorized to start fulfillment for this request.'))
            fulfillment = request._get_or_create_fulfillment()
            now = fields.Datetime.now()
            fulfillment.sudo().with_context(fulfillment_transition=True).write({
                'state': 'in_progress',
                'start_date': fulfillment.start_date or now,
            })
            request._transition(
                'in_fulfillment',
                event_type='fulfillment_started',
                message=_('Fulfillment started by %s.') % self.env.user.name,
            )
        return True

    def action_block(self):
        for request in self:
            request._ensure_single()
            if request.state != 'in_fulfillment':
                raise UserError(_('Only requests in fulfillment can be blocked.'))
            if not request.block_reason:
                raise ValidationError(_('A block reason is required.'))
            if not (request.fulfillment_owner_id == self.env.user or request._is_manager() or request._is_admin()):
                raise AccessError(_('You are not authorized to block this request.'))
            fulfillment = request._get_or_create_fulfillment()
            fulfillment.sudo().with_context(fulfillment_transition=True).write({'state': 'blocked', 'block_reason': request.block_reason})
            request._transition(
                'blocked',
                event_type='blocked',
                message=_('Request blocked: %s') % request.block_reason,
                reason=request.block_reason,
            )
        return True

    def action_unblock(self):
        for request in self:
            request._ensure_single()
            if request.state != 'blocked':
                raise UserError(_('Only blocked requests can be unblocked.'))
            if not (request.fulfillment_owner_id == self.env.user or request._is_manager() or request._is_admin()):
                raise AccessError(_('You are not authorized to unblock this request.'))
            fulfillment = request._get_or_create_fulfillment()
            fulfillment.sudo().with_context(fulfillment_transition=True).write({'state': 'in_progress', 'block_reason': False})
            request._transition(
                'in_fulfillment',
                {'block_reason': False},
                event_type='unblocked',
                message=_('Request returned to fulfillment by %s.') % self.env.user.name,
            )
        return True

    def action_mark_fulfilled(self):
        for request in self:
            request._ensure_single()
            if request.state != 'in_fulfillment':
                raise UserError(_('Only requests in fulfillment can be marked fulfilled.'))
            if not (request.fulfillment_owner_id == self.env.user or request._is_manager() or request._is_admin()):
                raise AccessError(_('You are not authorized to fulfill this request.'))
            fulfillment = request._get_or_create_fulfillment()
            now = fields.Datetime.now()
            fulfillment.sudo().with_context(fulfillment_transition=True).write({
                'state': 'fulfilled',
                'completion_date': now,
                'completion_notes': request.completion_notes or False,
            })
            request._transition(
                'fulfilled',
                {'fulfilled_at': now},
                event_type='fulfilled',
                message=_('Request fulfilled by %s.') % self.env.user.name,
            )
        return True

    def action_close(self):
        for request in self:
            request._ensure_single()
            if request.state != 'fulfilled':
                raise UserError(_('Only fulfilled requests can be closed.'))
            if not (request.requester_id == self.env.user or request._is_manager() or request._is_admin()):
                raise AccessError(_('You are not authorized to close this request.'))
            request._transition(
                'closed',
                {'closed_at': fields.Datetime.now()},
                event_type='closed',
                message=_('Request closed by %s.') % self.env.user.name,
            )
        return True

    def action_cancel(self):
        for request in self:
            request._ensure_single()
            if request.state in self.TERMINAL_STATES:
                raise UserError(_('This request is already closed or cancelled.'))
            if not (request.requester_id == self.env.user or request._is_manager() or request._is_admin()):
                raise AccessError(_('You are not authorized to cancel this request.'))
            if not request.cancellation_reason:
                raise ValidationError(_('A cancellation reason is required.'))
            request._transition(
                'cancelled',
                event_type='cancelled',
                message=_('Request cancelled by %s.') % self.env.user.name,
                reason=request.cancellation_reason,
            )
        return True

    def action_reopen(self):
        for request in self:
            request._ensure_single()
            if request.state != 'closed':
                raise UserError(_('Only closed requests can be reopened.'))
            if not (request._is_manager() or request._is_admin()):
                raise AccessError(_('Only an operations manager or administrator can reopen a request.'))
            if not request.change_request_reason:
                raise ValidationError(_('A reason is required when reopening a request.'))
            request._transition(
                'reopened',
                {'closed_at': False},
                event_type='reopened',
                message=_('Request reopened by %s: %s') % (self.env.user.name, request.change_request_reason),
                reason=request.change_request_reason,
            )
        return True
