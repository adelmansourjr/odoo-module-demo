# Operations Request & Approval Hub

An Odoo 19 module for structured internal requests, configurable approvals, fulfillment tracking, SLA visibility, notifications, and audit evidence.

## Repository layout

This repository contains the custom addon only. It is loaded by the adjacent Odoo 19 checkout through its `custom_addons` path.

- Module: `operations_request_hub/`
- Product requirements: `../../PRD_Operations_Request_Approval_Hub.md`
- Phase 1 assessment: [`docs/PHASE_1_ASSESSMENT.md`](docs/PHASE_1_ASSESSMENT.md)

## Current status

Phase 1 is complete: the PRD and existing scaffold have been assessed, the initial gap analysis is documented, and the feature branch is ready for core data-model work.

Implementation follows the PRD's staged order. Release 1 focuses on the core internal workflow foundation; portal, mobile, AI, and other deferred capabilities are not part of the initial build.

