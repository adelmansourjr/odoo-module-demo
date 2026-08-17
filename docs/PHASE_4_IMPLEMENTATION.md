# Phase 4 — configurable approvals and delegation

Phase 4 adds a versioned approval engine while retaining the original request-type approver as a compatible fallback.

## Delivered

- Added `operations.request.workflow` and `operations.request.workflow.step` configuration models.
- Workflows are versioned per company and can define ordered steps, required/optional steps, sequential or parallel approvers, and all/any/quorum completion rules.
- Approvers can be resolved from configured users, the request-type owner/approver, requester manager, department manager, budget owner, or operations administrators.
- A request snapshots the selected workflow version and current step. Every approval decision stores the workflow step record, accountable approver, acting user, sequence, and request version.
- Parallel steps keep a pending-approver set and only advance after their completion rule is met. Sequential steps expose exactly the next approver.
- Added time-bounded `operations.request.delegation` records. Delegation is scoped globally, to a request type, or to a workflow; the approval ledger preserves the original accountable approver and separately records the delegate who acted.
- Added administrator configuration screens for workflows, workflow steps, and delegations.

## Compatibility and safety

Request types without a workflow continue using the existing single `approver_id` path. Workflow request types no longer require a redundant default approver. The server validates unresolved required steps, self-approval, duplicate decisions for the same step/version, delegation windows, and delegation scope.
