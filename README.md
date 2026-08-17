# Operations Request & Approval Hub

An Odoo 19 module for structured internal requests, configurable approvals, fulfillment tracking, SLA visibility, notifications, and audit evidence.

## Repository layout

This repository contains the custom addon only. It is loaded by the adjacent Odoo 19 checkout through its `custom_addons` path.

- Module: `operations_request_hub/`
- Product requirements: `../../PRD_Operations_Request_Approval_Hub.md`
- Phase documentation: `docs/`

## Current status

Phases 1–12 are complete: the PRD and scaffold assessment is documented, the core data model and workflow are implemented, configurable approvals and delegation are enforced, calendar-aware SLA processing is scheduled and idempotent, confidentiality is enforced across related records, focused operational workspaces and reports are available, notifications and activities are idempotent, optional Odoo links are supported, and installation/upgrade/release validation is documented.

Implementation follows the PRD's staged order. Release 1 focuses on the core internal workflow foundation; portal, mobile, AI, and other deferred capabilities are not part of the initial build.

- Phase 1 assessment: [`docs/PHASE_1_ASSESSMENT.md`](docs/PHASE_1_ASSESSMENT.md)
- Phase 2 implementation notes: [`docs/PHASE_2_IMPLEMENTATION.md`](docs/PHASE_2_IMPLEMENTATION.md)
- Phase 3 implementation notes: [`docs/PHASE_3_IMPLEMENTATION.md`](docs/PHASE_3_IMPLEMENTATION.md)
- Phase 4 implementation notes: [`docs/PHASE_4_IMPLEMENTATION.md`](docs/PHASE_4_IMPLEMENTATION.md)
- Phase 5 implementation notes: [`docs/PHASE_5_IMPLEMENTATION.md`](docs/PHASE_5_IMPLEMENTATION.md)
- Phase 6 security notes: [`docs/PHASE_6_SECURITY.md`](docs/PHASE_6_SECURITY.md)
- Phase 7 interface notes: [`docs/PHASE_7_UI.md`](docs/PHASE_7_UI.md)
- Phase 8 notification notes: [`docs/PHASE_8_NOTIFICATIONS.md`](docs/PHASE_8_NOTIFICATIONS.md)
- Phase 9 reporting notes: [`docs/PHASE_9_REPORTING.md`](docs/PHASE_9_REPORTING.md)
- Phase 10 integration notes: [`docs/PHASE_10_INTEGRATIONS.md`](docs/PHASE_10_INTEGRATIONS.md)
- Phase 11 testing notes: [`docs/PHASE_11_TESTING.md`](docs/PHASE_11_TESTING.md)
- Phase 12 release notes: [`docs/PHASE_12_RELEASE.md`](docs/PHASE_12_RELEASE.md)
