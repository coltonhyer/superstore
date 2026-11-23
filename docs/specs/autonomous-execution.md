---
type: spec
title: "Opt-in autonomous execution and decision triage"
description: "Defines interactive approval defaults, explicit autonomous opt-in gates, safe failure halts, and separated human-audit decision visibility across delivery."
status: stable
verified: { by: 'human:Colton Hyer', at: 2026-12-13T22:04:05Z }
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
for explicit user sign-off. Autonomous mode is a run the user explicitly
authorized to proceed through to completion without approval prompts.
`Decisions for review` holds choices that change what is delivered, while
`Tactical decisions` holds routine implementation choices made without asking.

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
4. WHEN a spec (and plan, when used) is promoted in autonomous mode THEN the system SHALL proceed to execution without separate execution authorization

### R3: Conservative choices, safe halts, and decision visibility

**User Story:** As a user, I want unattended runs to pick conservative options, halt cleanly on failures, and separate product choices from routine ones, so that I can audit fast.

#### Acceptance Criteria

1. WHEN a choice needs user intent in autonomous mode (except an unresolved final-round blocker, which halts) THEN the system SHALL take the most conservative option satisfying approved requirements and re-review any resulting spec, plan, or code edit
2. IF an entry or approval gate fails, a review halts (`docs/specs/review-loop.md`), a promotion commit fails, or required verification fails THEN the system SHALL halt without claiming readiness, leaving any unpromoted `draft` or failed edits intact
3. WHEN an autonomous run halts THEN the system SHALL report the blocker and include every accumulated `Decisions for review` entry in full
4. The system SHALL list choices that change delivered behavior, scope beyond tests or documentation, or caller-visible behavior under `Decisions for review` (question, options, choice, reason, and evidence) in stage reports and any handoff note
5. The system SHALL list consequential routine implementation choices under `Tactical decisions`, one line each with evidence, in autonomous stage reports and any handoff note
