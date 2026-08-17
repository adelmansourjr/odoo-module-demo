# Phase 8 — notifications and activities

Phase 8 adds user-facing delivery without making mail delivery part of the transactional success path.

## Notification contract

The module provides templates for:

- Request submitted
- Approval required
- Request approved
- Request rejected
- Changes requested
- Request resubmitted
- Fulfillment assigned
- SLA approaching breach
- SLA breached
- Request fulfilled
- Request closed

Subjects and bodies intentionally contain only the request reference, state, deadline, and a prompt to open Odoo. They do not include request titles, descriptions, amounts, attachments, or confidential business content. Recipient access is still enforced by the request’s security policy.

## Idempotency and failure handling

`operations.request.notification` is an append-only delivery ledger keyed by a deterministic event key. A sent event is never sent again when a workflow retry reaches the same event. Failed delivery attempts are retained with their error message and may be retried safely.

Mail rendering and queue creation run inside a database savepoint. A missing mail server, invalid recipient, or template problem records a failed notification but cannot roll back a valid request transition or audit event.

## Activities

The request model maintains one active action activity for each required state:

| State | Activity | Owner |
|---|---|---|
| Awaiting Approval | Approval required | Pending approver(s) |
| Changes Requested | Clarification required | Requester |
| Approved | Fulfillment required | Fulfillment owner/type owner |
| Fulfilled | Requester confirmation required | Requester |

When the state changes, obsolete action activities are removed and the next required activity is created only if an equivalent active activity does not already exist. SLA activities use the same event-key protection as SLA audit events.

## Verification

The automated suite verifies notification creation, duplicate suppression, activity duplicate suppression, delegate-safe post-transition behavior, and the rule that mail failures do not invalidate workflow state.
