# Operations Request & Approval Hub

An Odoo 19 module for structured internal requests, configurable approvals, fulfillment tracking, SLA visibility, notifications, and audit evidence.

## Repository layout

This repository contains the custom addon only. It is loaded by the adjacent Odoo 19 checkout through its `custom_addons` path.

- Module: `operations_request_hub/`
- Product requirements: `../../PRD_Operations_Request_Approval_Hub.md`
- Phase documentation: `docs/`

## Current status

Phases 1–7 are complete: the PRD and scaffold assessment is documented, the core data model is implemented, workflow transitions and immutable audit events are enforced, approval workflows support ordered steps and delegation, calendar-aware SLA processing/escalation is scheduled and idempotent, confidentiality is enforced across related records, and focused approval/fulfillment workspaces are available.

Implementation follows the PRD's staged order. Release 1 focuses on the core internal workflow foundation; portal, mobile, AI, and other deferred capabilities are not part of the initial build.

- Phase 1 assessment: [`docs/PHASE_1_ASSESSMENT.md`](docs/PHASE_1_ASSESSMENT.md)
- Phase 2 implementation notes: [`docs/PHASE_2_IMPLEMENTATION.md`](docs/PHASE_2_IMPLEMENTATION.md)
- Phase 3 implementation notes: [`docs/PHASE_3_IMPLEMENTATION.md`](docs/PHASE_3_IMPLEMENTATION.md)
- Phase 4 implementation notes: [`docs/PHASE_4_IMPLEMENTATION.md`](docs/PHASE_4_IMPLEMENTATION.md)
- Phase 5 implementation notes: [`docs/PHASE_5_IMPLEMENTATION.md`](docs/PHASE_5_IMPLEMENTATION.md)
- Phase 6 security notes: [`docs/PHASE_6_SECURITY.md`](docs/PHASE_6_SECURITY.md)
- Phase 7 interface notes: [`docs/PHASE_7_UI.md`](docs/PHASE_7_UI.md)
