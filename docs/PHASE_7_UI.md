# Phase 7 — operational workspaces and interface hardening

Phase 7 turns the workflow foundation into focused workspaces for the three daily operating loops: submitting and tracking a request, making an approval decision, and executing fulfillment work. The interface is intentionally action-driven: users see the fields needed for the current state, while state transitions remain server-side methods with the authorization and audit controls implemented in earlier phases.

## Delivered workspaces

### Request intake and tracking

The existing request form remains the canonical record and now has dedicated operational entry points:

- Request users continue to use Requests and My Requests.
- Managers receive a Team Requests action with the normal request kanban/list/form views and an open-work default.
- Managers and auditors receive Operations Views for request and fulfillment oversight.
- Configuration remains restricted to administrators and retains separate screens for request types, workflows, SLAs, escalation rules, notifications, delegations, and teams.

The request form is still the source of truth for business details, requester context, confidentiality, SLA milestones, approval history, fulfillment, messages, and audit events. No duplicate workflow state is maintained in the UI layer.

### My Approvals

The approval action opens a purpose-built list and focused form for pending decisions. The list shows the request reference, title, type, requester, priority, current step, due date, SLA status, and state. The search view provides:

- Awaiting My Decision
- SLA At Risk
- SLA Breached
- High Priority
- grouping by request type, workflow step, and priority

The focused approval form provides read-only decision context, the request summary, decision notes, previous approval decisions, and chatter. Approve, Request Changes, and Reject are visible only while the request is pending approval. The server methods continue to require the correct approver, active delegate, or authorized administrator; hiding a button is not treated as a security boundary.

### Fulfillment Queue

Fulfillment is available as a kanban-first queue, with a list and form fallback. Cards and rows expose the request reference/title, requester, team, owner, priority, state, due date, SLA status, and evidence count. The search view provides:

- My Queue
- Open
- Blocked
- SLA Breached
- Completed
- grouping by state, team, and owner

The fulfillment form is state-aware. Start Fulfillment is available for planned work, Block is available for in-progress work, Unblock is available for blocked work, and Mark Fulfilled is available for in-progress work. Protected fields such as state and transition timestamps cannot be changed directly by ordinary users; the proxy actions call the request workflow methods, preserving the existing authorization, transition, and audit trail.

Evidence remains attached to the fulfillment record for operational usability and is also bound to the parent request for confidentiality enforcement. This prevents a binary attachment from becoming an alternate path around request record rules.

## Security and reliability decisions

- All new actions use existing model methods rather than direct state writes.
- Search domains are limited to operational queues; record rules still decide which rows the current user may actually read.
- Computed SLA status has a server-side search implementation so queue filters work without raw SQL or client-only filtering.
- Related fulfillment fields are read-only projections of the request and do not create competing sources of truth.
- Approval history is read-only in the focused approval view.
- Chatter and evidence remain subject to the Phase 6 parent-request security policy.
- Menu visibility is role-aware, but access remains enforced by ACLs, record rules, and model methods.
- Labels and field strings use Odoo translations where available; the views avoid hard-coded business logic in client-side expressions.

## Verification

The module was upgraded through Odoo's registry and all XML views were loaded during the module test run. The verification command is:

```bash
./.venv/bin/python odoo/odoo-bin -c odoo/odoo.conf -d odoo19_dev \
  -u operations_request_hub --test-enable \
  --test-tags /operations_request_hub --stop-after-init --log-level=test
```

The test suite includes the existing workflow, approval, delegation, SLA, and audit coverage plus direct confidentiality checks and the fulfillment evidence parent-binding invariant. Phase 7 deliberately does not add reporting dashboards or portal/mobile functionality; those remain later roadmap work rather than partially implemented UI.
