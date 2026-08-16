# Operations Request & Approval Hub

An Odoo 19 module for structured internal requests, configurable approvals, fulfillment tracking, SLA visibility, notifications, and audit evidence.

## Repository layout

This repository contains the custom addon only. It is loaded by the adjacent Odoo 19 checkout through its `custom_addons` path.

- Module: `operations_request_hub/`
- Product requirements: `../../PRD_Operations_Request_Approval_Hub.md`
- Phase documentation: `docs/`

## Current status

Phase 2 is complete: the PRD and scaffold assessment is documented, the core data model is implemented, separate approval/fulfillment records are wired into the existing actions, and the feature branch is ready for workflow configuration work.

Implementation follows the PRD's staged order. Release 1 focuses on the core internal workflow foundation; portal, mobile, AI, and other deferred capabilities are not part of the initial build.

- Phase 1 assessment: [`docs/PHASE_1_ASSESSMENT.md`](docs/PHASE_1_ASSESSMENT.md)
- Phase 2 implementation notes: [`docs/PHASE_2_IMPLEMENTATION.md`](docs/PHASE_2_IMPLEMENTATION.md)
