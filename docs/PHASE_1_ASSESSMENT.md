# Phase 1 Assessment: Operations Request & Approval Hub

Date: 2026-08-16
Source: `PRD_Operations_Request_Approval_Hub.md` v1.0
Module: `operations_request_hub`
Target: Odoo 19 Community

## 1. Release 1 scope

Release 1 is the core workflow foundation. The product must support:

- An active request-type catalog and configurable request forms.
- Draft creation, submission, approval, fulfillment, completion, and closure.
- Sequential approvals and the planned approval configuration primitives for parallel approvals.
- Monetary approval thresholds and dynamic approver resolution.
- Requester, approver, and fulfillment queues.
- Comments, attachments, email notifications, in-app notifications, and activities.
- SLA due dates, aging, first-decision timing, fulfillment timing, and total cycle timing.
- Record-level access control, confidentiality boundaries, and protected attachments.
- Append-only approval/rejection history and audit evidence for important changes.
- Basic list, kanban, form, activity, reporting, and search views.
- Integration hooks for Purchase, Expenses, Employees, and Helpdesk; these systems remain authoritative for their own transactions.

### Release 1 workflow target

The PRD's example lifecycle is:

```text
Draft -> Submitted -> Awaiting Approval -> Approved -> In Fulfillment
                                      |                  |
                                      v                  v
                              Changes Requested       Blocked
                                      |                  |
                                      v                  v
                                  Resubmitted       In Fulfillment
                                                         |
                                                         v
                                                     Fulfilled
                                                         |
                                                         v
                                      Awaiting Requester Confirmation -> Closed
```

Additional controlled paths are `Submitted -> Rejected`, `Approved -> Cancelled`, and `Closed -> Reopened`. The exact confirmation and reopening policy remains an implementation decision to settle before UAT.

## 2. Non-goals and deferred scope

The initial release does not replace Purchase, Expenses, Helpdesk, Maintenance, Employees, Accounting, or legally required HR/financial controls. It is not a general project-management system and does not include an arbitrary visual workflow designer, automatic policy-free approvals, AI decisions, native mobile apps, external customer support, or multi-company cross-database orchestration.

The PRD places delegation, escalation, bulk triage, dashboards, requester confirmation, controlled exports, configuration history, and SLA calendar exceptions in Release 1.1. Portal access, mobile optimization, external identity integrations, webhooks/API endpoints, AI request-type suggestions, duplicate detection, capacity forecasting, cross-company orchestration, and digital signatures are future scope.

## 3. Personas and responsibilities

| Persona | Primary responsibility | Release 1 need |
|---|---|---|
| Requester | Creates and tracks a business request | Drafts, guidance, validation, status, clarification, rejection reason |
| Approver | Makes a policy or budget decision | Focused queue, context, attachments, approve/reject/request changes, delegated action where allowed |
| Fulfillment owner | Executes approved work | Assigned queue, due date, progress, evidence, blocked/fulfilled actions |
| Department manager | Monitors department workload and control | Department queues, aging, bottlenecks, reporting, reassignment controls |
| Operations administrator | Configures and governs the hub | Request types, workflows, routing, SLAs, templates, controlled recovery |
| Auditor/compliance reviewer | Reviews evidence without operational ownership | Read-only decision history, field changes, conditions, attachments, export where authorized |

## 4. Business rules

The implementation must enforce these rules server-side:

1. A request requires a valid request type and all configured required fields before submission.
2. Submitted requests are read-only except where the active workflow step explicitly permits editing.
3. Every active request has exactly one current state and a responsible user or team.
4. Approval decisions require a valid assignment; self-approval is prohibited by default.
5. Rejection and return-for-changes actions require a reason/comment and preserve history.
6. Material changes, including amount, requester, request type, required-by date, business justification, confidentiality, and approval scope, trigger re-evaluation and may invalidate prior approval.
7. Deactivating a request type does not change existing requests; inactive types cannot be selected for new requests.
8. Due dates change only through explicit system events or authorized configuration changes.
9. Reopening and emergency override require authorization, a reason, and an audit event.
10. Confidential records, attachments, counts, dashboards, notifications, related suggestions, and exports must not leak to unauthorized users.
11. Delegation is bounded by start/end dates and preserves the accountable approver separately from the acting delegate.
12. Closing records completion time and final owner; timestamps are stored consistently and rendered in the user's timezone.

## 5. Proposed Release 1 security groups

| Group | Intended access |
|---|---|
| Request User | Create and view own requests; respond to permitted clarification; confirm completion |
| Request Approver | View assigned approvals; approve, reject, or request changes |
| Fulfillment User | View assigned fulfillment work; update state and evidence |
| Department Manager | View department requests, queues, and reports; manage authorized department work |
| Operations Administrator | Configure request types, workflows, SLAs, routing, notifications, and controlled overrides |
| Compliance Auditor | Read-only permitted request/audit data and evidence export |
| System Administrator | Technical administration and unrestricted configuration |

Security must combine Odoo groups, ACLs, record rules, company/department boundaries, and attachment checks. Visibility never implies action authority. Indirect disclosure through search, autocomplete, kanban counts, pivot/graph measures, chatter, email links, and exports must be tested.

## 6. Acceptance criteria

Release 1 is acceptable only when all of these pass:

- Users can create, save, edit, and submit requests with unique references and server-side validation.
- The correct workflow and approver resolve for each demo request type.
- Self-approval is blocked where configured.
- Approvers can approve, reject, or request changes; rejection and change requests require reasons.
- Returned requests preserve history and can be resubmitted.
- Approved requests reach the correct fulfillment queue and can be fulfilled with evidence.
- SLA dates use the configured calendar and timezone; approaching and breached work is visible to authorized users.
- Notifications are sent once per event and contain secure links.
- Unauthorized users cannot read restricted requests or attachments.
- Managers can see department queues and core KPIs; auditors can inspect complete decision and field-change history.
- Material changes after approval trigger configured reapproval behavior.
- Reopen and emergency override actions require authorization and a reason.
- Clean installation, upgrade, demo loading, and automated tests succeed on Odoo 19 with no known P0/P1 defects.

## 7. Existing scaffold

### Present

- `__manifest__.py` declares an installable application depending on `base`, `mail`, and `web`, with security, data, demo, request-type views, request views, and menus loaded.
- `models/request_type.py` defines `operations.request.type` with name, unique code, category, description, requester guidance, active flag, sequence, approval toggle, self-approval flag, one default approver, one default fulfillment owner/team, SLA hours, and request count.
- `models/request.py` defines `operations.request` with a generated reference, title, request type, requester, company, priority, description, business justification, amount/currency, required-by date, one approver, one fulfillment owner/team, timestamps, a simple SLA due date/status, reasons, completion notes, and active flag.
- The request model has server-side checks for non-negative amount, draft required-by dates, required submission content, missing approvers, self-approval, rejection/change/block reasons, and basic state/permission checks.
- Basic methods exist for submit, approve, reject, request changes, resubmit, start fulfillment, block, unblock, fulfill, close, and cancel. Chatter messages are posted for transitions.
- `views/operations_request_views.xml` provides list, form, kanban, search, queue filters, status decorations, readonly expressions, and action buttons. Request type views and menus also exist.
- Security XML declares the six named operational groups and basic request/request-type record rules. ACL CSV grants model-level rights for those groups.
- Demo data provides Purchase, Access, and Equipment types plus one demo request. Tests cover reference generation and a small set of happy-path/reason validation cases.

### Missing or insufficient for Release 1

| Area | Current gap | Required next work |
|---|---|---|
| Request type | Only one approver, one SLA duration, and one owner/team; no owner department, target response/completion SLAs, attachment/confirmation settings, confidentiality scope, form schema, or versioning | Core data-model phase |
| Request | No department/operational team, confidentiality, source channel, workflow/version reference, approval scope, confirmation/reopen fields, or material-change tracking | Core data-model phase |
| Workflow | State methods are hard-coded; no workflow definitions, step instances, sequence, parallel/quorum behavior, threshold rules, or resolver model | Workflow/configuration phases |
| Approval history | No separate approval model; decisions are only reflected in request fields/chatter | Approval-record phase |
| Fulfillment | No separate fulfillment model, progress history, evidence relation, next-review date, or completion permission boundary | Fulfillment-record phase |
| Audit | Chatter is not a structured append-only audit/event model and does not record blocked attempts, versions, sources, or old/new values consistently | Audit/security phase |
| SLA | Due date is `submission + sla_hours` using a fixed elapsed-hour delta; no working calendar, timezone policy, pause rules, response/completion metrics, scheduled processor, or idempotent escalation | SLA phase |
| Notifications | Transition chatter exists, but no mail templates, secure action links, activity lifecycle, escalation, or duplicate-send guard | Notifications phase |
| Security | Record rules are broad/simple and only cover requests/types; no department/confidentiality policy, attachment protection, approval-vs-visibility separation, export tests, or auditor evidence model | Security phase |
| UI/reporting | No focused approval view, fulfillment kanban/queues, configuration for workflows/SLAs, activity/pivot/graph reports, or KPI implementation | UI/reporting phases |
| Integrations | No Employee manager resolution or Purchase/Expenses/Helpdesk/Maintenance links and idempotency controls | Integration phase |
| Testing | Basic transaction tests only; no invalid-transition matrix, security leakage tests, notifications, SLA, integration, upgrade, or browser UI coverage | Testing/validation phases |

## 8. Phase 1 conclusions and implementation order

The current scaffold is a useful demonstrator, not a Release 1 foundation. Its state methods and basic views can inform the first implementation, but the next phase must establish the durable data model before extending workflow behavior. In particular, approval history, fulfillment records, workflow versioning, audit events, confidentiality, and resolver configuration must not be retrofitted as fields on the request alone.

Recommended delivery order:

```text
Core data model -> State machine -> Security -> Basic views
-> Approval records -> Fulfillment records -> SLA automation
-> Notifications -> Reporting -> Integrations -> Portal/advanced features
```

Before UAT, product ownership must resolve the PRD's open questions: pilot request types, monetary thresholds, material-change scope, paused SLA states, confidential-request visibility, fulfillment-team selection, requester confirmation, emergency override, retention/legal hold, rejected-request resubmission, authoritative integrated modules, approved confidential notification channels, configuration ownership, and expected volume.
