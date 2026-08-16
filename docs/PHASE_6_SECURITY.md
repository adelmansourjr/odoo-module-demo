# Phase 6 — security and confidentiality hardening

Phase 6 closes the indirect-disclosure paths around the request record. The policy is enforced by Odoo ACLs, record rules, stored polymorphic parent relations, and explicit server-side delegation checks. Menus and form visibility remain usability features only.

## Role matrix

| Role | Request visibility | Write scope | Actions | Confidentiality | Export behavior |
|---|---|---|---|---|---|
| Request User | Own requests | Own editable draft/returned requests | Submit, resubmit, cancel, close when authorized | Own records, including restricted | Standard Odoo export is limited to records returned by the same rules |
| Request Approver | Assigned approver/pending-step requests | Workflow action fields through server actions | Approve, reject, request changes | Assigned confidential/restricted requests are permitted | Can export only visible assigned records |
| Fulfillment User | Assigned fulfillment work | Fulfillment execution fields | Start, block, unblock, fulfill | Assigned confidential/restricted requests are permitted | Can export only visible assigned records |
| Operations Manager | Company requests classified internal/confidential, plus own requests | Manager-authorized request/fulfillment/configuration scope | Queue management and permitted workflow actions | Restricted records are excluded unless separately assigned | Can export only permitted company records |
| Operations Administrator | All company records through the administrator rule | Full operational configuration and overrides | All authorized actions; overrides remain audited | All classifications | Can export all records permitted by company context |
| Operations Auditor | Company internal/confidential requests and evidence | Read-only | Audit/evidence review | Restricted records are excluded by default | Read-only export of permitted evidence/records |

Standard Odoo export does not bypass record rules. The module does not grant a separate unrestricted export ACL; export results are therefore bounded by the same visibility policy as list, search, pivot, and graph queries.

## Confidentiality enforcement

- Request record rules now exclude `restricted` records from manager and auditor company-wide visibility while preserving access for the requester, assigned approver, assigned fulfillment owner, and administrators.
- Approval, fulfillment, audit, attachment, and chatter rules apply the same parent-request boundary. This prevents related records from becoming an alternate lookup path.
- `ir.attachment` and `mail.message` carry stored, indexed `operations_request_id` helper relations. These make polymorphic records addressable by normal Odoo record rules without restricting attachments/messages belonging to other models.
- Valid delegates receive narrowly scoped access to the pending request, related attachments, and chatter only while the delegation is active and applicable. The original approver remains the accountable owner.
- Direct reads are tested in addition to searches. An unauthorized user receives an access error when reading a known restricted attachment ID, and unauthorized rows do not appear in search results.

## Security test coverage

The automated suite covers requester/manager/auditor search visibility, restricted attachment and chatter visibility, direct attachment reads, fulfillment evidence inheritance, delegation access, immutable audit history, and the complete pre-existing workflow suite. The latest local Odoo run completed with 29 module tests (27 reported by Odoo's database-loading summary), 0 failures, and 0 errors.
