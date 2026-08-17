import base64
from datetime import timedelta

from odoo import fields
from odoo.exceptions import AccessError, ValidationError
from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase, new_test_user


class TestOperationsRequest(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Request = cls.env['operations.request']
        cls.RequestType = cls.env['operations.request.type']
        cls.RequestTeam = cls.env['operations.request.team']
        cls.Workflow = cls.env['operations.request.workflow']
        cls.WorkflowStep = cls.env['operations.request.workflow.step']
        cls.Delegation = cls.env['operations.request.delegation']
        cls.EscalationRule = cls.env['operations.request.escalation.rule']
        cls.admin = cls.env.ref('base.user_admin')
        cls.requester = new_test_user(
            cls.env,
            login='operations-test-requester',
            name='Operations Test Requester',
            groups='operations_request_hub.group_request_user',
        )
        cls.manager = new_test_user(
            cls.env,
            login='operations-test-manager',
            name='Operations Test Manager',
            groups='operations_request_hub.group_request_manager',
        )
        cls.auditor = new_test_user(
            cls.env,
            login='operations-test-auditor',
            name='Operations Test Auditor',
            groups='operations_request_hub.group_request_auditor',
        )
        cls.team = cls.RequestTeam.create({
            'name': 'Operations Test Fulfillment',
            'code': 'TEST_OPERATIONS',
            'manager_id': cls.admin.id,
        })
        cls.no_approval_type = cls.RequestType.create({
            'name': 'Test No Approval',
            'code': 'TEST_NO_APPROVAL',
            'approval_required': False,
            'owner_id': cls.admin.id,
            'fulfillment_team_id': cls.team.id,
            'fulfillment_owner_id': cls.admin.id,
            'sla_hours': 24,
        })
        cls.approval_type = cls.RequestType.create({
            'name': 'Test Approval',
            'code': 'TEST_APPROVAL',
            'approval_required': True,
            'owner_id': cls.admin.id,
            'fulfillment_team_id': cls.team.id,
            'approver_id': cls.admin.id,
            'fulfillment_owner_id': cls.admin.id,
            'sla_hours': 24,
        })

    def _create_request(self, request_type):
        return self.Request.create({
            'title': 'Test request',
            'request_type_id': request_type.id,
            'requester_id': self.requester.id,
            'description': '<p>Test details</p>',
            'business_justification': 'Test justification',
        })

    def test_reference_is_generated(self):
        request = self._create_request(self.no_approval_type)
        self.assertTrue(request.name.startswith('ORH-'))
        self.assertEqual(request.state, 'draft')
        self.assertEqual(request.audit_event_ids.mapped('event_type'), ['created'])

    def test_submit_without_approval_moves_to_approved(self):
        request = self._create_request(self.no_approval_type)
        request.action_submit()
        self.assertEqual(request.state, 'approved')
        self.assertTrue(request.submitted_at)
        self.assertTrue(request.approved_at)
        self.assertTrue(request.due_date)
        self.assertEqual(request.approval_ids.decision, 'auto_approved')

    def test_submit_requires_approval_owner(self):
        with self.assertRaises(ValidationError):
            self.RequestType.create({
                'name': 'Invalid Approval Type',
                'code': 'TEST_INVALID_APPROVAL',
                'approval_required': True,
                'sla_hours': 24,
            })

    def test_approval_workflow(self):
        request = self._create_request(self.approval_type)
        request = request.with_user(self.admin)
        request.action_submit()
        self.assertEqual(request.state, 'pending_approval')
        request.action_approve()
        self.assertEqual(request.state, 'approved')
        self.assertEqual(len(request.approval_ids), 1)
        self.assertEqual(request.approval_ids.acting_user_id, self.admin)
        request.action_start_fulfillment()
        self.assertEqual(len(request.fulfillment_ids), 1)
        self.assertEqual(request.fulfillment_ids.state, 'in_progress')
        request.action_mark_fulfilled()
        self.assertEqual(request.fulfillment_ids.state, 'fulfilled')
        request.action_close()
        self.assertEqual(request.state, 'closed')

    def test_versioned_sequential_workflow_advances_one_step_at_a_time(self):
        workflow = self.Workflow.create({
            'name': 'Two-step test workflow',
            'code': 'TEST_TWO_STEP',
            'version': 1,
        })
        self.WorkflowStep.create({
            'workflow_id': workflow.id,
            'sequence': 10,
            'name': 'Operations Review',
            'approver_type': 'fixed_user',
            'fixed_approver_id': self.admin.id,
        })
        self.WorkflowStep.create({
            'workflow_id': workflow.id,
            'sequence': 20,
            'name': 'Final Review',
            'approver_type': 'fixed_user',
            'fixed_approver_id': self.admin.id,
        })
        request_type = self.RequestType.create({
            'name': 'Two-step Request',
            'code': 'TEST_TWO_STEP_REQUEST',
            'approval_required': True,
            'workflow_id': workflow.id,
            'owner_id': self.admin.id,
            'fulfillment_owner_id': self.admin.id,
            'fulfillment_team_id': self.team.id,
            'sla_hours': 24,
        })
        request = self._create_request(request_type).with_user(self.admin)
        request.action_submit()
        self.assertEqual(request.state, 'pending_approval')
        self.assertEqual(request.current_workflow_step_id.name, 'Operations Review')
        request.action_approve()
        self.assertEqual(request.state, 'pending_approval')
        self.assertEqual(request.current_workflow_step_id.name, 'Final Review')
        request.action_approve()
        self.assertEqual(request.state, 'approved')
        self.assertEqual(request.approval_ids.mapped('workflow_step'), ['Operations Review', 'Final Review'])

    def test_time_bounded_delegation_preserves_accountability(self):
        delegate = new_test_user(
            self.env,
            login='operations-test-delegate',
            name='Operations Test Delegate',
            groups='base.group_user',
        )
        now = fields.Datetime.now()
        self.Delegation.create({
            'original_approver_id': self.admin.id,
            'delegate_id': delegate.id,
            'valid_from': now,
            'valid_until': now + timedelta(hours=2),
            'reason': 'Scheduled leave coverage.',
        })
        request = self._create_request(self.approval_type).with_user(self.admin)
        request.action_submit()
        request.sudo().with_user(delegate).action_approve()
        self.assertEqual(request.state, 'approved')
        self.assertEqual(request.approval_ids.approver_id, self.admin)
        self.assertEqual(request.approval_ids.acting_user_id, delegate)

    def test_submission_calculates_sla_milestones(self):
        request_type = self.no_approval_type
        request_type.working_calendar_id = self.env.company.resource_calendar_id
        request = self._create_request(request_type)
        request.action_submit()
        self.assertTrue(request.first_decision_due_date)
        self.assertTrue(request.approval_due_date)
        self.assertTrue(request.fulfillment_due_date)
        self.assertTrue(request.due_date)
        self.assertLessEqual(request.first_decision_due_date, request.due_date)

    def test_sla_cron_escalates_once_per_request_version_and_rule(self):
        request = self._create_request(self.no_approval_type)
        request.action_submit()
        request.sudo().write({
            'fulfillment_due_date': fields.Datetime.subtract(fields.Datetime.now(), hours=1),
            'due_date': fields.Datetime.subtract(fields.Datetime.now(), hours=1),
        })
        self.EscalationRule.create({
            'name': 'Immediate fulfillment escalation',
            'stage': 'fulfillment',
            'threshold_type': 'after_breach',
            'threshold_hours': 0,
            'escalation_level': 'owner',
        })
        request.cron_process_slas()
        first_event_count = len(request.audit_event_ids.filtered(lambda event: event.event_type == 'sla_escalated'))
        first_activity_count = len(request.activity_search(['mail.mail_activity_data_todo']))
        request.cron_process_slas()
        self.assertEqual(first_event_count, 2)
        self.assertEqual(len(request.audit_event_ids.filtered(lambda event: event.event_type == 'sla_escalated')), first_event_count)
        self.assertEqual(len(request.activity_search(['mail.mail_activity_data_todo'])), first_activity_count)
        self.assertTrue(request.sla_breach_sent)

    def test_restricted_requests_are_hidden_from_manager_and_auditor_searches(self):
        request = self._create_request(self.no_approval_type)
        request.confidentiality = 'restricted'
        manager_result = self.Request.with_user(self.manager).search([('id', '=', request.id)])
        auditor_result = self.Request.with_user(self.auditor).search([('id', '=', request.id)])
        requester_result = self.Request.with_user(self.requester).search([('id', '=', request.id)])
        self.assertFalse(manager_result)
        self.assertFalse(auditor_result)
        self.assertEqual(requester_result, request.with_user(self.requester))

    def test_restricted_attachments_and_chatter_follow_parent_access(self):
        request = self._create_request(self.no_approval_type)
        request.confidentiality = 'restricted'
        attachment = self.env['ir.attachment'].create({
            'name': 'restricted-evidence.txt',
            'datas': base64.b64encode(b'restricted evidence'),
            'res_model': 'operations.request',
            'res_id': request.id,
        })
        message = request.message_post(body='Restricted workflow note.')
        manager_attachments = self.env['ir.attachment'].with_user(self.manager).search([('id', '=', attachment.id)])
        manager_messages = self.env['mail.message'].with_user(self.manager).search([('id', '=', message.id)])
        requester_attachments = self.env['ir.attachment'].with_user(self.requester).search([('id', '=', attachment.id)])
        requester_messages = self.env['mail.message'].with_user(self.requester).search([('id', '=', message.id)])
        self.assertFalse(manager_attachments)
        self.assertFalse(manager_messages)
        self.assertEqual(requester_attachments, attachment.with_user(self.requester))
        self.assertEqual(requester_messages, message.with_user(self.requester))

    def test_unauthorized_direct_attachment_read_is_denied(self):
        request = self._create_request(self.no_approval_type)
        request.confidentiality = 'restricted'
        attachment = self.env['ir.attachment'].create({
            'name': 'restricted-direct-read.txt',
            'datas': base64.b64encode(b'restricted evidence'),
            'res_model': 'operations.request',
            'res_id': request.id,
        })
        with self.assertRaises(AccessError):
            attachment.with_user(self.manager).read(['datas'])

    def test_fulfillment_evidence_inherits_parent_confidentiality(self):
        request = self._create_request(self.no_approval_type).with_user(self.admin)
        request.confidentiality = 'restricted'
        request.action_submit()
        request.action_start_fulfillment()
        fulfillment = request.fulfillment_ids
        evidence = self.env['ir.attachment'].create({
            'name': 'restricted-fulfillment-evidence.txt',
            'datas': base64.b64encode(b'restricted fulfillment evidence'),
        })
        fulfillment.evidence_attachment_ids = [(4, evidence.id)]
        self.assertEqual(evidence.sudo().operations_request_id, request)
        manager_result = self.env['ir.attachment'].with_user(self.manager).search([('id', '=', evidence.id)])
        requester_result = self.env['ir.attachment'].with_user(self.requester).search([('id', '=', evidence.id)])
        self.assertFalse(manager_result)
        self.assertEqual(requester_result, evidence.with_user(self.requester))

    def test_fulfillment_state_requires_workflow_action(self):
        request = self._create_request(self.no_approval_type).with_user(self.admin)
        request.action_submit()
        request.action_start_fulfillment()
        fulfillment = request.fulfillment_ids.with_user(self.manager)
        with self.assertRaises(UserError):
            fulfillment.write({'state': 'fulfilled'})

    def test_workflow_notifications_and_activities_are_idempotent(self):
        request = self._create_request(self.approval_type).with_user(self.admin)
        request.action_submit()
        notifications = request.notification_ids
        self.assertTrue(notifications.filtered(lambda notification: notification.event_type == 'submitted'))
        self.assertTrue(notifications.filtered(lambda notification: notification.event_type == 'approval_required'))
        approval_activities = self.env['mail.activity'].sudo().search([
            ('res_model', '=', 'operations.request'),
            ('res_id', '=', request.id),
            ('summary', '=', 'Approval required'),
        ])
        self.assertEqual(len(approval_activities), 1)
        notification_count = len(request.notification_ids)
        request._notify_event('approval_required')
        request._schedule_action_activity()
        self.assertEqual(len(request.notification_ids), notification_count)
        self.assertEqual(self.env['mail.activity'].sudo().search_count([
            ('res_model', '=', 'operations.request'),
            ('res_id', '=', request.id),
            ('summary', '=', 'Approval required'),
        ]), 1)

    def test_request_analysis_exposes_kpis_without_duplicate_requests(self):
        request = self._create_request(self.no_approval_type).with_user(self.admin)
        request.action_submit()
        report_rows = self.env['operations.request.report'].search([('request_id', '=', request.id)])
        self.assertEqual(len(report_rows), 1)
        self.assertEqual(report_rows.request_id, request)
        self.assertEqual(report_rows.state, 'approved')
        self.assertGreaterEqual(report_rows.approval_count, 1)
        self.assertGreaterEqual(report_rows.total_cycle_hours, 0)

    def test_optional_integration_rejects_wrong_target_and_keeps_install_dependency_free(self):
        request = self._create_request(self.no_approval_type)
        partner = self.env['res.partner'].search([], limit=1)
        with self.assertRaises(ValidationError):
            self.env['operations.request.link'].link_existing(request, 'employee', partner)
        if 'hr.employee' not in self.env.registry.models:
            self.assertFalse(request.requester_employee_ref)
            self.assertFalse(request.integration_link_ids)
        if 'purchase.order' not in self.env.registry.models:
            with self.assertRaises(UserError):
                self.env['operations.request.link'].create_or_link(
                    request, 'purchase', 'purchase.order', values={'origin': request.name},
                )

    def test_request_changes_and_resubmit(self):
        request = self._create_request(self.approval_type).with_user(self.admin)
        request.action_submit()
        request.change_request_reason = 'Please provide the target system.'
        request.action_request_changes()
        self.assertEqual(request.state, 'changes_requested')
        request.action_resubmit()
        self.assertEqual(request.state, 'pending_approval')
        self.assertFalse(request.change_request_reason)
        self.assertEqual(request.request_version, 2)
        self.assertEqual(len(request.approval_ids), 1)

    def test_approval_history_is_immutable(self):
        request = self._create_request(self.approval_type).with_user(self.admin)
        request.action_submit()
        request.approval_comment = 'Approved for the pilot.'
        request.action_approve()
        approval = request.approval_ids
        with self.assertRaises(UserError):
            approval.sudo().write({'decision_comment': 'Tampered'})
        with self.assertRaises(UserError):
            approval.sudo().unlink()

    def test_audit_history_is_immutable_and_records_transitions(self):
        request = self._create_request(self.approval_type).with_user(self.admin)
        request.action_submit()
        request.action_approve()
        event_types = request.audit_event_ids.mapped('event_type')
        self.assertEqual(event_types, ['created', 'submitted', 'approved'])
        with self.assertRaises(UserError):
            request.audit_event_ids.sudo().write({'reason': 'Tampered'})
        with self.assertRaises(UserError):
            request.audit_event_ids.sudo().unlink()

    def test_invalid_transition_is_rejected_by_the_model(self):
        request = self._create_request(self.no_approval_type).with_user(self.admin)
        with self.assertRaises(UserError):
            request.action_start_fulfillment()

    def test_material_change_invalidates_approval_and_increments_version(self):
        request = self._create_request(self.approval_type).with_user(self.admin)
        request.action_submit()
        request.action_approve()
        request.write({'amount': 250})
        self.assertEqual(request.state, 'pending_approval')
        self.assertEqual(request.request_version, 2)
        self.assertTrue(request.reapproval_required)
        self.assertIn('amount', request.reapproval_reason)
        self.assertIn('material_change', request.audit_event_ids.mapped('event_type'))
        self.assertIn('reapproval_required', request.audit_event_ids.mapped('event_type'))
        request.action_approve()
        self.assertEqual(request.state, 'approved')
        self.assertFalse(request.reapproval_required)
        self.assertEqual(request.approval_ids.mapped('request_version'), [1, 2])

    def test_closed_request_can_be_reopened_with_reason(self):
        request = self._create_request(self.approval_type).with_user(self.admin)
        request.action_submit()
        request.action_approve()
        request.action_start_fulfillment()
        request.action_mark_fulfilled()
        request.action_close()
        request.change_request_reason = 'The delivered result needs a controlled revision.'
        request.action_reopen()
        self.assertEqual(request.state, 'reopened')
        self.assertIn('reopened', request.audit_event_ids.mapped('event_type'))
        request.action_resubmit()
        self.assertEqual(request.state, 'pending_approval')
        self.assertEqual(request.request_version, 2)

    def test_rejection_is_persisted_as_an_approval_record(self):
        request = self._create_request(self.approval_type).with_user(self.admin)
        request.action_submit()
        request.rejection_reason = 'Insufficient justification.'
        request.action_reject()
        self.assertEqual(request.state, 'rejected')
        self.assertEqual(request.approval_ids.decision, 'rejected')
        self.assertEqual(request.approval_ids.decision_comment, 'Insufficient justification.')

    def test_required_attachment_is_validated_at_submission(self):
        attachment_type = self.RequestType.create({
            'name': 'Attachment Required',
            'code': 'TEST_ATTACHMENT_REQUIRED',
            'approval_required': False,
            'attachment_required': True,
            'fulfillment_owner_id': self.admin.id,
            'sla_hours': 24,
        })
        request = self._create_request(attachment_type)
        with self.assertRaises(ValidationError):
            request.action_submit()
        self.env['ir.attachment'].create({
            'name': 'supporting-evidence.txt',
            'datas': base64.b64encode(b'phase two evidence'),
            'res_model': 'operations.request',
            'res_id': request.id,
        })
        request.action_submit()
        self.assertEqual(request.state, 'approved')

    def test_archived_request_type_cannot_be_used_for_new_requests(self):
        archived_type = self.RequestType.create({
            'name': 'Archived Type',
            'code': 'TEST_ARCHIVED',
            'approval_required': False,
            'fulfillment_owner_id': self.admin.id,
            'sla_hours': 24,
        })
        archived_type.active = False
        with self.assertRaises(ValidationError):
            self._create_request(archived_type)

    def test_existing_request_remains_linked_to_archived_type(self):
        request_type = self.RequestType.create({
            'name': 'Historical Type',
            'code': 'TEST_HISTORICAL',
            'approval_required': False,
            'fulfillment_owner_id': self.admin.id,
            'sla_hours': 24,
        })
        request = self._create_request(request_type)
        request_type.active = False
        self.assertFalse(request_type.active)
        self.assertEqual(request.request_type_id, request_type)

    def test_negative_amount_is_rejected(self):
        with self.assertRaises(ValidationError):
            self._create_request(self.no_approval_type).write({'amount': -1})

    def test_reapproval_keeps_previous_decision_history(self):
        request = self._create_request(self.approval_type).with_user(self.admin)
        request.action_submit()
        request.change_request_reason = 'Add the target system.'
        request.action_request_changes()
        request.action_resubmit()
        request.action_approve()
        self.assertEqual(len(request.approval_ids), 2)
        self.assertEqual(request.approval_ids.mapped('decision'), ['changes_requested', 'approved'])
        self.assertEqual(request.approval_ids.mapped('request_version'), [1, 2])

    def test_fulfillment_constraints_are_server_side(self):
        request = self._create_request(self.no_approval_type)
        with self.assertRaises(ValidationError):
            self.env['operations.request.fulfillment'].create({
                'request_id': request.id,
                'state': 'blocked',
            })
        with self.assertRaises(ValidationError):
            self.env['operations.request.fulfillment'].create({
                'request_id': request.id,
                'state': 'fulfilled',
            })

    def test_fulfillment_block_reason_and_history(self):
        request = self._create_request(self.no_approval_type).with_user(self.admin)
        request.action_submit()
        request.action_start_fulfillment()
        request.block_reason = 'Waiting for supplier confirmation.'
        request.action_block()
        fulfillment = request.fulfillment_ids
        self.assertEqual(fulfillment.state, 'blocked')
        self.assertEqual(fulfillment.block_reason, 'Waiting for supplier confirmation.')
        self.assertEqual(len(request.approval_ids), 1)
        request.action_unblock()
        request.completion_notes = 'Supplier confirmation received.'
        request.action_mark_fulfilled()
        self.assertEqual(fulfillment.state, 'fulfilled')
        self.assertEqual(fulfillment.completion_notes, 'Supplier confirmation received.')

    def test_block_requires_reason(self):
        request = self._create_request(self.no_approval_type)
        request = request.with_user(self.admin)
        request.action_submit()
        request.action_start_fulfillment()
        with self.assertRaises(ValidationError):
            request.action_block()
        request.block_reason = 'Waiting for supplier confirmation'
        request.action_block()
        self.assertEqual(request.state, 'blocked')
