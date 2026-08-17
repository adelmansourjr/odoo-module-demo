# Phase 10 — optional Odoo integrations

The module integrates conservatively with optional Odoo applications. Purchase, HR, Expenses, Helpdesk, and Maintenance are not hard dependencies, so the core workflow installs cleanly when those applications are absent.

## Employee context

When `hr.employee` is installed, the requester’s employee record is resolved by user and company. The request stores:

- Employee reference
- Job title
- Department, when the request did not already specify one
- Requester manager, when the employee has a manager with a linked user
- Department manager, when the department manager has a linked user

The resolved employee is also stored in the idempotent linked-record table.

## Downstream links

`operations.request.link` supports one primary link per request and integration type:

- Purchase order or purchase request
- Expense
- Helpdesk ticket
- Maintenance request
- Employee context

Links are explicit, validated against the integration type, company-safe through the parent request, and idempotent. A different record cannot silently replace an existing primary link. `operations.request.link.create_or_link()` supports both an existing record and explicit application-specific create values, but refuses to fabricate incomplete purchase, expense, helpdesk, or maintenance records. An authorized Operations Manager or Administrator must provide the target application’s required business data.

This boundary prevents duplicate downstream transactions and keeps the core module independent of optional application schemas. Future application-specific adapters can add controlled create-or-link methods without changing the request history model.
