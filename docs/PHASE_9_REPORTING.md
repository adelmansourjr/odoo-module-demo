# Phase 9 — operational reporting

Phase 9 adds a read-only analytical model, `operations.request.report`, backed by one SQL-view row per request. The transaction model remains the source of truth; the report view provides stable dimensions and measures for Odoo pivot, graph, list, and export views.

## Available dimensions

- Request, company, request type, department, requester
- Approver, fulfillment owner, operational team
- Confidentiality, priority, state, SLA status
- Submitted, first decision, approved, fulfillment started, fulfilled, and closed timestamps

## Available measures

- Request count
- Amount
- First-decision hours
- Approval-cycle hours
- Fulfillment hours
- Total-cycle hours
- Aging days for open requests
- Approval decision count
- Rejection count
- Change-request/rework count
- Fulfillment record count

The Operations Views menu exposes Request Analysis with pivot, graph, and list modes. Filters include open, SLA breached, rejected, and returned-for-changes requests, with grouping by state, type, department, requester, approver, and fulfillment owner.

## KPI definitions

| KPI | Formula | Inclusion behavior |
|---|---|---|
| First-decision time | First approval, rejection, change-request, or auto-approval timestamp minus submission timestamp | Measured in elapsed hours; empty until a decision exists |
| Approval-cycle time | Final approval timestamp minus submission timestamp | Empty until approved |
| Fulfillment time | Fulfilled timestamp minus approved timestamp | Empty until fulfilled |
| Total-cycle time | Closed timestamp, otherwise fulfilled timestamp, minus submission timestamp | Open requests use current database time for operational aging |
| SLA compliance | Completion timestamp compared with request due date | Completed requests are on-time or late; open requests are on-track, at-risk, or breached |
| Rework rate | Requests with one or more change-request decisions divided by submitted requests | The report exposes the numerator per request; aggregate as `rework_count > 0` |
| Rejection rate | Requests with one or more rejection decisions divided by submitted requests | The report exposes the numerator per request |
| Aging | Current time minus submission timestamp for non-terminal requests | Cancelled, rejected, fulfilled, and closed requests report zero active aging |

All timestamps are stored in UTC by Odoo and rendered in the user timezone. The report does not expose restricted rows to managers or auditors because its record rules follow the parent request confidentiality boundary.
