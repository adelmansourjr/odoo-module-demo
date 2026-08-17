from odoo import fields, models, tools


class OperationsRequestReport(models.Model):
    """One analytical row per request for operational reporting.

    This is a read-only database view. Transactional workflow data remains in
    ``operations.request``; the view only exposes stable dimensions, counts,
    and duration measures needed by pivot, graph, and export users.
    """

    _name = 'operations.request.report'
    _description = 'Operations Request Analysis'
    _auto = False
    _rec_name = 'request_id'
    _order = 'submitted_at desc, id desc'

    request_id = fields.Many2one('operations.request', string='Request', readonly=True)
    company_id = fields.Many2one('res.company', readonly=True)
    request_type_id = fields.Many2one('operations.request.type', string='Request Type', readonly=True)
    requester_id = fields.Many2one('res.users', string='Requester', readonly=True)
    approver_id = fields.Many2one('res.users', string='Approver', readonly=True)
    fulfillment_owner_id = fields.Many2one('res.users', string='Fulfillment Owner', readonly=True)
    operational_team_id = fields.Many2one('operations.request.team', string='Operational Team', readonly=True)
    department = fields.Char(readonly=True)
    confidentiality = fields.Selection(related='request_id.confidentiality', readonly=True)
    priority = fields.Selection(related='request_id.priority', readonly=True)
    state = fields.Selection(related='request_id.state', readonly=True)
    sla_status = fields.Selection([
        ('none', 'Not Started'),
        ('on_track', 'On Track'),
        ('at_risk', 'At Risk'),
        ('breached', 'Breached'),
        ('completed_on_time', 'Completed On Time'),
        ('completed_late', 'Completed Late'),
    ], readonly=True)
    amount = fields.Monetary(readonly=True)
    currency_id = fields.Many2one('res.currency', readonly=True)
    submitted_at = fields.Datetime(readonly=True)
    first_decision_at = fields.Datetime(readonly=True)
    approved_at = fields.Datetime(readonly=True)
    fulfillment_started_at = fields.Datetime(readonly=True)
    fulfilled_at = fields.Datetime(readonly=True)
    closed_at = fields.Datetime(readonly=True)
    due_date = fields.Datetime(string='SLA Due', readonly=True)
    first_decision_hours = fields.Float(string='First Decision Hours', readonly=True, aggregator='avg')
    approval_cycle_hours = fields.Float(string='Approval Cycle Hours', readonly=True, aggregator='avg')
    fulfillment_hours = fields.Float(string='Fulfillment Hours', readonly=True, aggregator='avg')
    total_cycle_hours = fields.Float(string='Total Cycle Hours', readonly=True, aggregator='avg')
    aging_days = fields.Float(string='Aging Days', readonly=True, aggregator='avg')
    approval_count = fields.Integer(string='Approval Decisions', readonly=True, aggregator='sum')
    rejection_count = fields.Integer(string='Rejections', readonly=True, aggregator='sum')
    rework_count = fields.Integer(string='Change Requests', readonly=True, aggregator='sum')
    fulfillment_count = fields.Integer(string='Fulfillment Records', readonly=True, aggregator='sum')
    is_open = fields.Boolean(string='Open', readonly=True)

    def init(self):
        tools.drop_view_if_exists(self.env.cr, self._table)
        self.env.cr.execute(f"""
            CREATE OR REPLACE VIEW {self._table} AS (
                SELECT
                    r.id AS id,
                    r.id AS request_id,
                    r.company_id AS company_id,
                    r.request_type_id AS request_type_id,
                    r.requester_id AS requester_id,
                    r.approver_id AS approver_id,
                    r.fulfillment_owner_id AS fulfillment_owner_id,
                    r.operational_team_id AS operational_team_id,
                    r.department AS department,
                    r.confidentiality AS confidentiality,
                    r.priority AS priority,
                    r.state AS state,
                    r.amount AS amount,
                    company.currency_id AS currency_id,
                    r.submitted_at AS submitted_at,
                    first_decision.first_decision_at AS first_decision_at,
                    r.approved_at AS approved_at,
                    fulfillment.fulfillment_started_at AS fulfillment_started_at,
                    r.fulfilled_at AS fulfilled_at,
                    r.closed_at AS closed_at,
                    r.due_date AS due_date,
                    CASE
                        WHEN r.submitted_at IS NULL OR r.due_date IS NULL THEN 'none'
                        WHEN r.state IN ('fulfilled', 'closed')
                            AND COALESCE(r.closed_at, r.fulfilled_at) <= r.due_date
                            THEN 'completed_on_time'
                        WHEN r.state IN ('fulfilled', 'closed') THEN 'completed_late'
                        WHEN CURRENT_TIMESTAMP > r.due_date THEN 'breached'
                        WHEN r.due_date <= CURRENT_TIMESTAMP + INTERVAL '24 hours' THEN 'at_risk'
                        ELSE 'on_track'
                    END AS sla_status,
                    CASE WHEN first_decision.first_decision_at IS NOT NULL AND r.submitted_at IS NOT NULL
                        THEN EXTRACT(EPOCH FROM first_decision.first_decision_at - r.submitted_at) / 3600.0
                        ELSE 0 END AS first_decision_hours,
                    CASE WHEN r.approved_at IS NOT NULL AND r.submitted_at IS NOT NULL
                        THEN EXTRACT(EPOCH FROM r.approved_at - r.submitted_at) / 3600.0
                        ELSE 0 END AS approval_cycle_hours,
                    CASE WHEN r.fulfilled_at IS NOT NULL AND r.approved_at IS NOT NULL
                        THEN EXTRACT(EPOCH FROM r.fulfilled_at - r.approved_at) / 3600.0
                        ELSE 0 END AS fulfillment_hours,
                    CASE WHEN COALESCE(r.closed_at, r.fulfilled_at) IS NOT NULL AND r.submitted_at IS NOT NULL
                        THEN EXTRACT(EPOCH FROM COALESCE(r.closed_at, r.fulfilled_at) - r.submitted_at) / 3600.0
                        WHEN r.submitted_at IS NOT NULL
                        THEN EXTRACT(EPOCH FROM CURRENT_TIMESTAMP - r.submitted_at) / 3600.0
                        ELSE 0 END AS total_cycle_hours,
                    CASE WHEN r.submitted_at IS NOT NULL AND r.state NOT IN ('closed', 'rejected', 'cancelled', 'fulfilled')
                        THEN EXTRACT(EPOCH FROM CURRENT_TIMESTAMP - r.submitted_at) / 86400.0
                        ELSE 0 END AS aging_days,
                    COALESCE(decisions.approval_count, 0) AS approval_count,
                    COALESCE(decisions.rejection_count, 0) AS rejection_count,
                    COALESCE(decisions.rework_count, 0) AS rework_count,
                    COALESCE(fulfillment.fulfillment_count, 0) AS fulfillment_count,
                    r.state NOT IN ('closed', 'rejected', 'cancelled') AS is_open
                FROM operations_request r
                JOIN res_company company ON company.id = r.company_id
                LEFT JOIN LATERAL (
                    SELECT MIN(a.decision_at) AS first_decision_at
                    FROM operations_request_approval a
                    WHERE a.request_id = r.id
                      AND a.decision IN ('approved', 'rejected', 'changes_requested', 'auto_approved')
                ) first_decision ON TRUE
                LEFT JOIN LATERAL (
                    SELECT
                        COUNT(*) AS approval_count,
                        COUNT(*) FILTER (WHERE a.decision = 'rejected') AS rejection_count,
                        COUNT(*) FILTER (WHERE a.decision = 'changes_requested') AS rework_count
                    FROM operations_request_approval a
                    WHERE a.request_id = r.id
                ) decisions ON TRUE
                LEFT JOIN LATERAL (
                    SELECT
                        MIN(f.start_date) AS fulfillment_started_at,
                        COUNT(*) AS fulfillment_count
                    FROM operations_request_fulfillment f
                    WHERE f.request_id = r.id
                ) fulfillment ON TRUE
            )
        """)
