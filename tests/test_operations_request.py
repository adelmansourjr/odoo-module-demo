from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase, new_test_user


class TestOperationsRequest(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Request = cls.env['operations.request']
        cls.RequestType = cls.env['operations.request.type']
        cls.admin = cls.env.ref('base.user_admin')
        cls.requester = new_test_user(
            cls.env,
            login='operations-test-requester',
            name='Operations Test Requester',
            groups='base.group_user',
        )
        cls.no_approval_type = cls.RequestType.create({
            'name': 'Test No Approval',
            'code': 'TEST_NO_APPROVAL',
            'approval_required': False,
            'fulfillment_owner_id': cls.admin.id,
            'sla_hours': 24,
        })
        cls.approval_type = cls.RequestType.create({
            'name': 'Test Approval',
            'code': 'TEST_APPROVAL',
            'approval_required': True,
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

    def test_submit_without_approval_moves_to_approved(self):
        request = self._create_request(self.no_approval_type)
        request.action_submit()
        self.assertEqual(request.state, 'approved')
        self.assertTrue(request.submitted_at)
        self.assertTrue(request.approved_at)
        self.assertTrue(request.due_date)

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
        request.action_start_fulfillment()
        request.action_mark_fulfilled()
        request.action_close()
        self.assertEqual(request.state, 'closed')

    def test_request_changes_and_resubmit(self):
        request = self._create_request(self.approval_type).with_user(self.admin)
        request.action_submit()
        request.change_request_reason = 'Please provide the target system.'
        request.action_request_changes()
        self.assertEqual(request.state, 'changes_requested')
        request.action_resubmit()
        self.assertEqual(request.state, 'pending_approval')
        self.assertFalse(request.change_request_reason)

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
