# Phase 3 — workflow integrity and auditability

Phase 3 makes the request lifecycle enforceable at the model layer. UI visibility is only a convenience; the transition rules, protected fields, and approval invalidation are enforced by server-side methods and constraints.

## Delivered

- Added an immutable `operations.request.audit.event` ledger. Creation, submission, approval decisions, returns, resubmission, fulfillment transitions, closure, cancellation, reopening, material changes, and reapproval requirements are recorded with actor, timestamp, source, request version, state change, reason, and field context.
- Centralized state changes in a transition map and `_transition()` helper. Invalid transitions now fail with a clear `UserError` even when called through RPC or scripted access.
- Added `reopened` as an explicit state and `action_reopen()`. Only an operations manager or administrator can reopen a closed request, and a reason is required before it can be resubmitted.
- Protected material request fields after submission. A normal user must first receive a change request. An administrator’s material edit after approval invalidates the prior approval, increments `request_version`, moves the request back to approval, records the change, and suspends active fulfillment.
- Kept approval history immutable. Reapproval creates new approval decisions while preserving previous versions and audit events.

## State transition contract

| Current state | Allowed next states |
|---|---|
| Draft | Awaiting Approval, Approved, Cancelled |
| Submitted | Awaiting Approval, Approved, Rejected, Cancelled |
| Awaiting Approval | Approved, Rejected, Changes Requested, Cancelled |
| Changes Requested | Awaiting Approval, Cancelled |
| Approved | In Fulfillment, Awaiting Approval, Cancelled |
| In Fulfillment | Blocked, Fulfilled, Awaiting Approval, Cancelled |
| Blocked | In Fulfillment, Awaiting Approval, Cancelled |
| Fulfilled | Closed, Awaiting Approval |
| Closed | Reopened |
| Reopened | Awaiting Approval, Cancelled |

Rejected and Cancelled are terminal. A reopened request must be resubmitted, which creates a new request version before a new approval decision is recorded.
