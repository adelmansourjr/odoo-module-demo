# Phase 12 — installation, upgrade, UAT, and release

## Clean installation

Create a fresh Odoo database, initialize the standard minimum modules, install the addon, and run the addon test suite:

```bash
./.venv/bin/python odoo/odoo-bin db init odoo19_operations_release
./.venv/bin/python odoo/odoo-bin module install \
  -c odoo/odoo.conf \
  -d odoo19_operations_release \
  operations_request_hub
./.venv/bin/python odoo/odoo-bin server \
  -c odoo/odoo.conf \
  -d odoo19_operations_release \
  --test-enable \
  --test-tags /operations_request_hub \
  --stop-after-init \
  --http-port=8071 \
  --log-level=test
```

## Upgrade validation

```bash
./.venv/bin/python odoo/odoo-bin server \
  -c odoo/odoo.conf \
  -d odoo19_dev \
  -u operations_request_hub \
  --stop-after-init \
  --http-port=8070
```

The upgrade gate is: registry loads, analytical view initializes, XML external IDs resolve, ACL and record rules load, and existing request records remain readable.

## Manual UAT script

1. Create and save an access request as a Request User.
2. Submit it and confirm a unique reference, SLA dates, approval activity, and notification ledger rows.
3. As the approver, request changes with a reason.
4. As the requester, update and resubmit; confirm prior approval history remains immutable.
5. Approve the request and confirm the fulfillment activity and queue row.
6. Start fulfillment, block it with a reason, unblock it, and upload evidence.
7. Mark it fulfilled and confirm requester confirmation activity.
8. Close it as the requester.
9. Review Request Analysis as a manager and verify counts, cycle measures, and SLA filters.
10. Review the audit trail as an auditor and verify restricted requests remain hidden.

## Rollback and support

- Take a database and filestore backup before upgrading.
- If the upgrade fails, restore the backup and keep the previous module version; do not manually delete workflow or audit tables.
- If mail delivery fails, inspect `operations.request.notification` records and retry failed events after correcting mail configuration; workflow state is already safe.
- If an optional downstream application is unavailable, remove or correct the explicit link after confirming the target document’s lifecycle in that application.
- Preserve audit and notification history during incident response.

## Known limitations

- Purchase, Expense, Helpdesk, and Maintenance adapters are explicit link integrations; they do not create application-specific documents without the target application’s required business data.
- The current report view provides operational KPIs and views, not a separate executive dashboard layout.
- The Odoo web tour is registered for browser test execution; CI execution of browser tours depends on the deployment’s Odoo browser-test runner configuration.
