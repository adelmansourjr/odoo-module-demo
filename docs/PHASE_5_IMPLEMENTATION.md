# Phase 5 — calendar-aware SLAs and idempotent escalation

Phase 5 adds operational deadline management that is visible on each request and safe to execute from the scheduled job repeatedly.

## Delivered

- Request types now support a working calendar plus first-decision, approval, fulfillment, completion, and warning-hour SLA policies.
- Submission calculates milestone deadlines with `resource.calendar.plan_hours()` when a calendar is configured, with a deterministic elapsed-hours fallback when it is not.
- Requests expose first-decision, approval, fulfillment, and overall due dates. Fulfillment deadlines are refreshed from the approval/start point when approval completes.
- Added `operations.request.escalation.rule` with stage, before-deadline/after-breach threshold, sequence, and recipient level configuration.
- Added an hourly `ir.cron` job that evaluates open requests, schedules actionable `mail.activity` reminders, records SLA events in the immutable audit ledger, and updates processing markers.
- Every warning, breach, and escalation rule has a unique request/version/stage key. Re-running the cron therefore does not duplicate activities or audit events.
- Added administrator screens for SLA escalation rules and exposed SLA milestones on request/request-type forms.

## Runtime behavior

The active SLA stage is first decision while submitted, approval while awaiting approval, fulfillment while approved/in fulfillment/blocked, and completion otherwise. Warning and breach activities go to the active approver or fulfillment owner. Escalation rules can route to the responsible owner, owner manager, department manager, or operations administrator.
