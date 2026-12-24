---
type: spec
title: "Plans, execution, and handoff history"
description: "Defines how the delivery plugin validates approved specs, uses optional plans for complex work, executes directly to completion, verifies real behavior end-to-end, and summarizes results."
status: stable
verified: { by: 'human:Colton Hyer', at: 2026-12-24T01:30:03Z }
tags: [delivery-plugin, implementation-planning, code-review, verification, agent-skills]
references: [docs/specs/okf-documents.md, docs/specs/specifications.md, docs/specs/review-loop.md, docs/specs/autonomous-execution.md]
---

# Plans, execution, and handoff history

## Introduction

The `delivery` plugin turns approved specs into working changes using optional
planning when complexity warrants it, direct implementation, real
end-of-change behavioral verification, final review, and concise
completion reporting. In this spec, "the system" means the `delivery` plugin
as a whole.

A "plan" is a document splitting one substantial change into units of work. A
"unit of work" is a planned unit or an independently delegated subtask. A
"change check" is a change-specific check passed from requirements or spec work.
A "pre-existing defect" is a defect present before the current change began. In
delegated non-review work, "routine work" covers bounded lookups, mechanical
edits, and running explicit test or check commands, "ordinary work" covers
standard implementation and test authoring, and "high-risk work" covers
diagnosis, behavioral end-to-end verification, and hard-to-reverse changes such
as authentication, secrets, migrations, or public contracts.

Out of scope:

- OKF schema, folders, statuses, and approval commits (`docs/specs/okf-documents.md`)
- Requirements intake and spec authoring (`docs/specs/specifications.md`)
- Fresh-context review loops and scope triage (`docs/specs/review-loop.md`)
- Autonomous mode rules and decision reporting (`docs/specs/autonomous-execution.md`)
- Naming specific model vendors or hardcoded model names

## Requirements

### R1: Approved input and optional planning

**User Story:** As a user, I want implementation to build only from approved specs and skip heavyweight plans on small changes, so that clarity stays high without bogging down routine work.

#### Acceptance Criteria

1. IF a repository spec or plan file is `draft`, `deprecated`, invalid-status, uncommitted, or has uncommitted edits (or a repository plan lacks `status`) THEN the system SHALL refuse to use it and return it to its owning workflow regardless of verbal approval
2. IF a committed repository spec without edits has no `status` or frontmatter, or a spec or plan is not a repository file, THEN the system SHALL use it only after explicit user approval, or under `docs/specs/autonomous-execution.md` in autonomous mode
3. WHEN a change spans multiple components or migrations, has risky ordering, or the user asks for a plan THEN the system SHALL obtain an approved plan (or clean autonomous promotion under `docs/specs/autonomous-execution.md`) before changing code
4. WHEN none of those planning triggers apply and the change is small and self-contained THEN the system SHALL allow building directly from approved specs without a plan once execution is requested, carrying change checks into verification
5. WHILE in interactive mode, the system SHALL start implementation after a plan is written only upon separate explicit execution authorization, because plan approval alone does not authorize execution

### R2: Lightweight plan structure

**User Story:** As a user, I want any plan we write to focus on concrete outcomes and checks instead of bookkeeping, so that it stays useful without micromanaging execution.

#### Acceptance Criteria

1. Each plan SHALL cover one independently integrable change and link each implemented spec by its repository path or external user-supplied identity
2. Each plan SHALL state the motivation, overall approach, units of work with observable deliverables and dependencies, relevant files or constraints, and concrete completion checks covering every supplied change check
3. A plan SHALL NOT record live execution progress

### R3: Direct execution

**User Story:** As a user, I want capable agents free to explore, edit, commit, and delegate sensibly during implementation, so that execution moves smoothly without mechanical friction.

#### Acceptance Criteria

1. WHEN executing approved work THEN the system SHALL leave file order, exploration strategy, commit grouping, and whether to delegate to the implementing agent within the guardrails below
2. IF a plan conflicts with an implemented spec THEN the system SHALL follow the spec
3. The system SHALL leave unrelated user changes in the working copy untouched
4. The system SHALL fix a pre-existing defect only when blocking or authorized, obtaining a user decision first (or handling under `docs/specs/autonomous-execution.md`) if observable behavior changes
5. The system SHALL NOT push, open pull or merge requests, merge, or deploy
6. WHEN delegating independent tasks in parallel THEN the system SHALL keep modified file sets disjoint and recover from failures or escalate without silently skipping work
7. WHEN an implemented spec or plan must change mid-execution THEN the system SHALL pause affected work until the revised document is approved under `docs/specs/okf-documents.md`
8. IF execution cannot complete THEN the system SHALL stop cleanly and report what blocked it without claiming completion
9. WHEN a unit of work completes before dependent work builds on it THEN the system SHALL confirm its deliverable and unit-scoped checks pass, resolving failures before starting dependent work
10. The system SHALL allow optional checkpoint review under `docs/specs/review-loop.md` after a shared-contract, migration, or otherwise risky unit without requiring per-unit review on every unit or replacing completion review
11. WHEN delegating non-review subtasks across delivery with selectable controls THEN the system SHALL set available tier or effort to task risk (low routine, balanced ordinary, strongest permitted high-risk) instead of inheriting by default

### R4: End-of-change behavioral verification

**User Story:** As a user, I want verification to trace the real implemented behavior end-to-end against my specs, so that passing an isolated unit test never hides a broken path.

#### Acceptance Criteria

1. WHEN verifying a change THEN the system SHALL inspect the actual diff and live state, tracing real execution paths, edge cases, and callers against approved intent and change checks rather than relying solely on isolated unit tests
2. WHEN a change is edited after a check ran THEN the system SHALL rerun affected checks or report earlier results as stale
3. IF a required check cannot be run or scope or intent is incomplete THEN the system SHALL report the exact gap and never count it as a pass
4. A verification report SHALL claim only what live evidence establishes, naming the state inspected, checks run with results, and any failed, stale, or unverified areas
5. WHILE verifying, the system SHALL NOT alter implementation code or commit changes
6. WHEN a user asks for verification outside an execution run THEN the system SHALL verify the named change under the same evidence rules

### R5: Final review and completion reporting

**User Story:** As a user, I want a final check and a clear summary of what was built, checked, and decided, so that I can trust finished work quickly.

#### Acceptance Criteria

1. WHEN implementation work finishes THEN the system SHALL run whole-change verification and the completion review gate under `docs/specs/review-loop.md`
2. The system SHALL NOT report a change ready while any required check failed, is stale, or could not run, or without a clean completion review
3. WHEN finishing a change THEN the system SHALL deliver a concise completion summary covering what changed, checks run and results, known limits, incidental pre-existing fixes, and any autonomous decisions (`docs/specs/autonomous-execution.md`)
4. WHEN finishing a substantial multi-part change, an autonomous run (including a spec-only or plan-only run), or when asked for a durable record THEN the system SHALL write one `type: handoff` note in the notes folder citing relevant or implemented specs and any plan by repository path or external identity
5. A handoff note SHALL summarize applicable checks run and results, review outcomes, incidental pre-existing fixes, known limits, and any autonomous decisions under `docs/specs/autonomous-execution.md`
6. WHEN a completion handoff note is written THEN the system SHALL commit it cleanly without unrelated files, leaving the note intact and reporting the failure without claiming completion if committing fails
