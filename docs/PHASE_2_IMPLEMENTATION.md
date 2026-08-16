# Phase 2 Implementation Notes

Date: 2026-08-16

Phase 2 turns the initial request scaffold into a durable data-model foundation. It deliberately does not attempt to finish the configurable workflow engine, SLA scheduler, notification templates, or integrations; those remain later phases.

## Data model

### Request type configuration

`operations.request.type` now supports:

- An accountable request-type owner.
- Company scope and an operational fulfillment team relation.
- Default fulfillment owner and backward-compatible legacy team label.
- Default SLA hours.
- Approval-required and self-approval-prevention policies.
- Required attachment and requester-confirmation settings.
- Active/archive behavior that preserves historical links.

New fields are implemented in `models/request_type.py`. A server-side constraint rejects non-positive SLA values and approval-required types without an approver.

### Fulfillment teams

`operations.request.team` in `models/request_team.py` provides a small company-scoped team registry with:

- Unique per-company code.
- Active/archive flag and ordering.
- Team manager and members.
- Description and request count.

This avoids storing a fulfillment team only as an unstructured label while retaining the legacy label for existing/demo data.

### Requests

`operations.request` in `models/request.py` now includes:

- Department and operational team.
- Internal/confidential/restricted classification.
- Request version.
- Current fulfillment team relation.
- Approval comment, cancellation reason, confirmation policy, and request attachment count.
- One-to-many approval history and fulfillment records.

Server-side validation now rejects archived request types for new requests, mismatched companies, empty HTML descriptions, negative amounts, missing required attachments, and submissions without an owner/team. Existing requests remain linked when their type is archived. SLA status calculation was also corrected so rejected/cancelled requests without a completion timestamp do not cause a comparison error.

### Approval history

`operations.request.approval` in `models/request_approval.py` stores one immutable decision row per decision:

- Request and workflow-step label.
- Accountable approver.
- Acting user.
- Decision and comment.
- Decision timestamp.
- Approval sequence.
- Request version.

Approval, rejection, change-request, and auto-approval actions create separate records with `sudo()` from the server-side transition. `write()` and deletion are blocked so normal users cannot edit or erase decision history.

### Fulfillment records

`operations.request.fulfillment` in `models/request_fulfillment.py` stores execution state separately from approvals:

- Request, fulfillment team, and owner.
- Start and completion timestamps.
- Planned, in-progress, blocked, fulfilled, and cancelled states.
- Block reason and completion notes.
- Evidence attachments.

Starting, blocking, unblocking, and completing a request update the fulfillment record without modifying approval records. Blocked work and fulfilled work have database-level validation for their required reason/timestamp.

## Access control and views

- `security/ir.model.access.csv` adds model permissions for teams, approval history, and fulfillment records.
- `security/operations_request_security.xml` adds company/team visibility and requester, approver, manager, fulfillment, auditor, and administrator rules.
- `views/operations_request_team_views.xml` adds team list/form/search screens.
- Request-type configuration screens expose the new owner, team, SLA, attachment, and confirmation settings.
- Request screens expose department, confidentiality, version, attachment count, approval history, and fulfillment history.
- Approval and fulfillment history is embedded read-only in the request form.

## Tests and validation

The Phase 2 test suite covers:

- Separate approval records for auto-approval, approval, rejection, and requested changes.
- Immutable approval history.
- Request version increments and preservation of prior decisions across resubmission.
- Fulfillment record lifecycle and blocked/fulfilled constraints.
- Required attachment submission behavior.
- Archived request types and historical links.
- Negative amounts and generated references.
- Existing approval and fulfillment workflows.

Validated against the configured Odoo 19 database:

- `--test-enable --test-tags /operations_request_hub`: 15 tests, 0 failed, 0 errors.
- Upgrade-only `-u operations_request_hub --stop-after-init`: successful registry load.
- Latest upgrade log: no warnings or errors.
- Python compilation and `git diff --check`: passed.
