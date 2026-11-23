---
type: spec
title: "Review loop and finding dispositions"
description: "Defines fresh-context review at delivery completion, approval, and on-request boundaries, bounded review retries, scope discipline, and unavailable-reviewer fallbacks."
status: stable
verified: { by: 'human:Colton Hyer', at: 2026-12-13T22:04:05Z }
tags: [delivery-plugin, code-review, specifications, implementation-planning, agent-skills]
references: [docs/specs/specifications.md, docs/specs/plan-execution.md, docs/specs/autonomous-execution.md, docs/specs/okf-documents.md]
---

# Review loop and finding dispositions

## Introduction

Fresh-context review catches author blind spots at meaningful boundaries —
finished implementations, optional execution checkpoints, specs or plans before
approval, and changes reviewed on request. Workflow review gates bound their
retries so work either passes cleanly or escalates rather than looping
indefinitely.

In this spec, "the system" means the `delivery` plugin's skills. A "workflow
review gate" is a review run inside spec, plan, optional execution checkpoint, or
completion delivery workflows; a "standalone review" is a one-shot read-only
review requested outside those workflows. An "independent review" is a review by
a distinct reviewer with no author conversation history that returns usable
findings or an explicit clean assessment. A "material" revision is one that
changes observable behavior or scope. A `Blocking` finding is one that makes the
artifact or change wrong: a correctness defect, a missing requirement or scope
gap, a false claim about code or docs, a broken caller or leftover shim, or a
test that mocks away or skips the changed behavior; other defects or polish are
`Non-blocking`. A "clean review" is a pass
that raises no `Blocking` finding that holds (so no blocking edit is required)
and leaves no unresolved user-intent question. A "reviewed draft" is a draft
whose current text already received a clean review (or disclosed interactive
`R3.4` fallback) with no later material edit. "Self-review" is a review
performed by the author without a fresh context under `R3.4`. Unless explicitly
scoped to interactive mode, criteria asking to consult or escalate to the user
delegate unattended runs to `docs/specs/autonomous-execution.md`.

Out of scope:

- Spec structure and requirements intake (`docs/specs/specifications.md`)
- Document schemas, statuses, and commits (`docs/specs/okf-documents.md`)
- Implementation execution, verification, and completion reporting (`docs/specs/plan-execution.md`)
- Autonomous halts and decision recording (`docs/specs/autonomous-execution.md`)
- Naming specific model vendors or hardcoded model names

## Requirements

### R1: Fresh independent review at key gates

**User Story:** As a user, I want completed changes, significant specs or plans, and changes I ask to have reviewed checked cleanly, so that author blind spots and broken seams are caught without ceremonial overhead.

#### Acceptance Criteria

1. WHEN an implementation finishes THEN the system SHALL run a fresh-context review with no author conversation history against the approved intent before reporting ready, unless interactive self-review fallback applies
2. WHEN a spec, plan, or revision is proposed for approval THEN the system SHALL run an independent review (or interactive fallback under `R3.4`) before promotion, skipping interactively for non-material edits or explicitly approved reviewed drafts
3. WHEN reviewing a revised, merged, or split spec THEN the system SHALL compare against both the approved requirements and the last approved version of each affected spec so inherited external behavior is not silently dropped
4. WHEN reviewing a spec or plan proposing new behavior THEN the system SHALL check claims about existing code and callers without flagging unimplemented target behavior as a defect
5. WHEN reviewing an optional execution checkpoint THEN the system SHALL run an independent review (unless interactive fallback applies) of completed units against approved intent without flagging unbuilt downstream work or un-updated callers as defects
6. WHILE executing any review pass, the system SHALL NOT modify repository files or commit changes
7. WHEN reviewing code or user-facing documentation changes THEN the system SHALL inspect changed files, affected callers and non-transitional leftover shims on moved, renamed, or removed symbols, backing code for edited docs, and applicable behavior tests
8. WHEN a user asks for a standalone review THEN the system SHALL inspect the named change (or current changes) without author history if authored here (unless `R3.4` fallback applies), reporting `Blocking` or `Non-blocking` findings or no blockers
9. WHEN dispatching an independent review on a host with selectable controls THEN the system SHALL select a strong available tier or effort matching or exceeding the work checked, disclosing any restriction without halting if forced lower

### R2: Bounded convergence and defect accountability

**User Story:** As a user, I want every review pass to resolve confirmed blockers completely and bound retries, so that gates either pass cleanly or escalate instead of looping.

#### Acceptance Criteria

1. WHEN a workflow review gate raises findings THEN the system SHALL distinguish `Blocking` from `Non-blocking` findings and resolve every holding `Blocking` finding across all instances of that defect class before advancing
2. WHEN a workflow review gate edit is made to fix a blocker or resolve user intent THEN the system SHALL re-run review (with fresh context unless interactive fallback applies) and advance only after a clean review
3. `Non-blocking` findings SHALL NOT force another review pass
4. The system SHALL bound retries at any workflow review gate, reconsidering the approach before a final pass and halting to report open findings if that pass is not a clean review
5. The system SHALL NOT dismiss a finding without verifiable evidence from the repository, stated request, or recorded requirements
6. The system SHALL record review findings and outcomes in conversation or a report, never inside the spec or plan under review

### R3: Scope discipline and unavailable reviewers

**User Story:** As a user, I want scope creep caught and non-independent reviews disclosed, so that unapproved additions do not slip in and trust boundaries stay visible.

#### Acceptance Criteria

1. WHEN a workflow review gate finds observable behavior or scope beyond approved requirements THEN the system SHALL raise it with the user before keeping it interactively, or handle it under `docs/specs/autonomous-execution.md` in autonomous mode
2. IF a confirmed out-of-scope addition at a workflow review gate conflicts with approved requirements or is unnecessary THEN the system SHALL remove it, while allowing non-behavioral support work such as tests or documentation to stay
3. The system SHALL NOT add prose to a spec or plan solely to appease a reviewer
4. WHILE in interactive mode, IF an independent reviewer is unavailable, fails, or returns nothing usable THEN the system SHALL fall back to disclosed self-review (within the gate's retry cap at workflow gates), halting if self-review cannot complete
5. WHILE in autonomous mode, IF an independent reviewer cannot run, fails, or returns nothing usable THEN the system SHALL halt under `docs/specs/autonomous-execution.md` without falling back to self-review
