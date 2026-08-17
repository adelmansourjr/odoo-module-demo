# Phase 11 — testing and quality gates

The module test suite covers the core transaction model, security policy, notifications, reporting, optional integrations, and workflow transitions.

## Current automated coverage

- Request creation, sequencing, constraints, archived types, and required content
- Submission, auto-approval, sequential approval, rejection, request changes, resubmission, closure, reopening, and cancellation
- Material-change reapproval and immutable approval/audit history
- Delegation accountability and delegated transition side effects
- SLA calculation, calendar deadlines, escalation, and idempotent cron processing
- Requester, manager, auditor, approver, and fulfillment confidentiality boundaries
- Direct attachment access and fulfillment evidence parent binding
- Protected fulfillment state transitions
- Notification/event idempotency and action-activity deduplication
- Analytical report row and KPI availability
- Optional integration target validation and dependency-free installation behavior
- Registered Odoo web tour coverage for Operations Hub navigation and Request Analysis loading

## Commands

```bash
./.venv/bin/python -m compileall -q custom_addons/operations_request_hub
./.venv/bin/python odoo/odoo-bin server \
  -c odoo/odoo.conf \
  -d odoo19_dev \
  -u operations_request_hub \
  --test-enable \
  --test-tags /operations_request_hub \
  --stop-after-init \
  --http-port=8070 \
  --log-level=test
```

The HTTP port is intentionally alternate in the validation command because the local interactive Odoo server normally occupies port 8069.

The browser tour is registered in `static/tests/tours/operations_request_hub_tour.js` and is intended for Odoo’s web test runner; the same navigation was also exercised manually against the local server during release validation.
