---
type: spec
title: "Opt-in autonomous execution and decision triage"
description: "Defines interactive approval defaults, explicit autonomous opt-in gates, safe failure halts, and separated human-audit decision visibility across delivery."
status: stable
verified: { by: 'human:Colton Hyer', at: 2026-12-24T01:30:03Z }
tags: [delivery-plugin, autonomous-execution, specifications, implementation-planning, agent-skills]
references: [docs/specs/okf-documents.md, docs/specs/specifications.md, docs/specs/review-loop.md, docs/specs/plan-execution.md]
---

# Opt-in autonomous execution and decision triage

## Introduction

Every `delivery` approval gate waits for the user unless the user explicitly
authorizes an unattended run up front. An unattended run relies on approved
requirements and clean fresh review, halts cleanly on blockers, and surfaces
non-obvious choices apart from routine implementation decisions so the user can
audit quickly afterward.

In this spec, "the system" means the `delivery` plugin's skills. Interactive mode
is the default, in which approval gates — requirements approval, spec
approval, plan approval when a plan is used, and execution authorization (always
separate after a plan, or a build request without one) — wait
for explicit user sign-off. Autonomous mode is a run the user explicitly authorized to proceed through
the requested stages without approval prompts. A "material choice" is a
choice that changes delivered behavior, anything a caller can see, or scope
beyond tests and documentation. `Decisions for review` holds material choices
made without asking, while `Tactical decisions` holds consequential routine
implementation choices made without asking.

Out of scope:

- OKF `verified` formatting (`docs/specs/okf-documents.md`)
- Requirements elicitation and spec format (`docs/specs/specifications.md`)
- Fresh-context review loops (`docs/specs/review-loop.md`)
- Planning, implementation, verification, and handoffs (`docs/specs/plan-execution.md`)

## Requirements

### R1: Opt-in

**User Story:** As a user, I want approval gates to wait for my sign-off unless unattended execution is explicitly authorized for the run, so that nothing is approved or started by accident.

#### Acceptance Criteria

1. WHILE unattended execution is not explicitly authorized for the run, the system SHALL wait for explicit user approval at every approval gate
2. The system SHALL recognize explicit unattended authorization only when stated directly by the user or passed explicitly by an authorized orchestrator or run configuration
3. WHEN a prompt uses multi-stage phrasing such as "implement this ticket end-to-end" or "take this spec to code" THEN the system SHALL NOT treat it as authorization for autonomous mode
4. WHEN a request asks to preserve, save, or commit a document THEN the system SHALL NOT treat it as authorization for autonomous mode

### R2: Replacing human approval when unattended

**User Story:** As a user running unattended, I want independent checks to stand in for my sign-off without guessing missing intent, so that execution proceeds safely without manual prompts.

#### Acceptance Criteria

1. WHILE in autonomous mode, the system SHALL require explicitly approved requirements before unattended spec drafting, halting if requirements are missing, unapproved, contradictory, or incomplete
2. WHILE in autonomous mode, the system SHALL NOT skip explicit human approval when planning or building from a supplied repository spec lacking `status` or frontmatter, or a non-repository spec or plan, halting unless explicitly approved up front
3. WHILE in autonomous mode, the system SHALL substitute a clean independent review (`docs/specs/review-loop.md`) for human approval before promoting a spec or plan with autonomous `verified` metadata (`docs/specs/okf-documents.md`)
4. WHEN a spec (and plan, when used) is promoted in autonomous mode and the request includes building THEN the system SHALL proceed to execution without separate execution authorization
5. WHEN the final requested spec or plan is promoted in autonomous mode and the request does not include building THEN the system SHALL record the completion handoff (`docs/specs/plan-execution.md`) and stop without starting implementation

### R3: Material choices, safe halts, and decision visibility

**User Story:** As a user, I want unattended runs to make low-risk material choices, halt cleanly on blockers, and record decisions in durable handoffs, so that I can audit fast without digging through logs.

#### Acceptance Criteria

1. WHEN a material choice needs user intent in autonomous mode (except an unresolved final-round blocker, which halts) THEN the system SHALL take the lowest-risk option satisfying approved requirements — preserving existing external behavior outside the change, avoiding irreversible commitments, and leaving out unrequested scope — and re-review any resulting spec, plan, or code edit
2. IF an entry or approval gate fails, a review halts (`docs/specs/review-loop.md`), a promotion or handoff commit fails, or required verification fails THEN the system SHALL halt without claiming readiness, leaving any unpromoted `draft`, uncommitted promotion, uncommitted handoff, or failed edits intact
3. WHEN an autonomous run halts THEN the system SHALL write the blocker and any accumulated `Decisions for review` entry in full to an uncommitted `type: handoff` document in the notes folder (updating an existing uncommitted handoff for this run rather than creating a second) and to the final response
4. The system SHALL list every material choice made without asking under `Decisions for review` (question, options, choice, reason, and evidence) in the run's final response and handoff note, omitting the section when empty
5. The system SHALL list consequential routine implementation choices under `Tactical decisions`, one line each with evidence, in the run's final response and handoff note, omitting the section when empty
