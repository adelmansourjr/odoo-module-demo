from odoo import api, fields, models


class OperationsRequestTeam(models.Model):
    _name = 'operations.request.team'
    _description = 'Operations Request Fulfillment Team'
    _order = 'sequence, name, id'

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True, index=True)
    active = fields.Boolean(default=True)
    sequence = fields.Integer(default=10)
    company_id = fields.Many2one(
        'res.company',
        required=True,
        default=lambda self: self.env.company,
        index=True,
        ondelete='restrict',
    )
    manager_id = fields.Many2one(
        'res.users',
        string='Team Manager',
        domain=[('share', '=', False)],
    )
    member_ids = fields.Many2many(
        'res.users',
        'operations_request_team_user_rel',
        'team_id',
        'user_id',
        string='Members',
        domain=[('share', '=', False)],
    )
    description = fields.Text(translate=True)
    request_count = fields.Integer(compute='_compute_request_count')

    _code_company_uniq = models.Constraint(
        'unique(code, company_id)',
        'The fulfillment team code must be unique per company.',
    )

    @api.depends('name')
    def _compute_request_count(self):
        Request = self.env['operations.request']
        counts = {
            team.id: count
            for team, count in Request._read_group(
                [('fulfillment_team_id', 'in', self.ids)],
                ['fulfillment_team_id'],
                ['__count'],
            )
        }
        for team in self:
            team.request_count = counts.get(team.id, 0)
