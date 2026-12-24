---
type: spec
title: "Open Knowledge Format documents"
description: "Defines the compact OKF v0.2 frontmatter schema, document folders, discovery and lifecycle gotchas, approval commits, and non-binding notes for the delivery plugin."
status: stable
verified: { by: 'human:Colton Hyer', at: 2026-12-24T01:30:03Z }
tags: [delivery-plugin, okf, specifications, implementation-planning, agent-skills]
references: [docs/specs/specifications.md, docs/specs/review-loop.md, docs/specs/plan-execution.md, docs/specs/autonomous-execution.md]
---

# Open Knowledge Format documents

## Introduction

Every durable `delivery` document (`spec`, `plan`, `handoff`, and `note`) is a
plain Markdown file with standard Open Knowledge Format (OKF) v0.2 YAML
frontmatter stored in predictable repository folders under Git or Jujutsu.
This spec states the small local schema, folder defaults, and lifecycle gotchas
that keep documents consistent across runs. In this spec, "the system" means the
`delivery` plugin's skills; a `spec`, `handoff`, or `note` is "current" when its `status` is `stable` or absent, while a `plan` is "current" only when its `status` is `stable`.

Out of scope:

- Spec authoring and requirements intake (`docs/specs/specifications.md`)
- Fresh-context review (`docs/specs/review-loop.md`)
- Planning, execution, verification, and handoff content (`docs/specs/plan-execution.md`)
- Autonomous execution rules (`docs/specs/autonomous-execution.md`)
- `maintenance` plugin documents under `docs/standards/` and `docs/reviews/`

## Requirements

### R1: Frontmatter schema and folders

**User Story:** As a maintainer of a repository using the plugin, I want generated specs, plans, and notes to share one lightweight OKF schema and predictable folder layout, so that repository documents stay consistent across runs.

#### Acceptance Criteria

1. Every `delivery` document SHALL begin with standard YAML frontmatter matching the schema under `Constraints` and using repo-relative paths without leading slashes
2. The system SHALL store a document at the user-named path, otherwise the folder in root `AGENTS.md` or an existing host file, otherwise `docs/specs/` for `spec`, `docs/plans/` for `plan`, and `docs/notes/` for `handoff` and `note`
3. The system SHALL NOT create `index.md` or `log.md` files, because document frontmatter serves as the index

### R2: Document discovery and lifecycle gotchas

**User Story:** As a maintainer, I want drafts and retired docs handled consistently across runs, so that work never builds on unapproved or superseded behavior.

#### Acceptance Criteria

1. WHEN discovering documents THEN the system SHALL skip `deprecated` documents by default and avoid treating `draft` or invalid-status documents as approved
2. WHEN locating which spec owns a domain during spec work THEN the system SHALL allow inspecting `draft` spec frontmatter and bodies without treating them as approved specs
3. WHEN creating or revising a spec or plan THEN the system SHALL set `status: draft` and omit any `verified` field until it is approved
4. WHEN a replacement with `supersedes` is promoted to `stable` after any full split set is approved THEN the system SHALL mark its migrated repository targets `status: deprecated`, never retiring targets from a `draft` or incomplete split
5. IF a `supersedes` target is missing or lacks frontmatter THEN the system SHALL leave repository files unchanged for that target, ignoring missing paths and reporting frontmatterless ones

### R3: Approval, promotion, and commits

**User Story:** As a user, I want saving a draft separated from approving a document, so that commits never silently promote unapproved work and approvals record cleanly.

#### Acceptance Criteria

1. The system SHALL promote a spec or plan to `status: stable` only after any required review passes (`docs/specs/review-loop.md`) and either explicit human approval of the current text (with no later material edit) or clean independent review in authorized autonomous mode (`docs/specs/autonomous-execution.md`)
2. WHEN a spec or plan clears any required review (`docs/specs/review-loop.md`) and has explicit human approval of the current text (with no later material edit) or clean autonomous review THEN the system SHALL promote it to `status: stable`, record `verified`, and retire completed `supersedes` targets
3. WHEN a spec or plan is promoted THEN the system SHALL commit only the approved document and any targets retired by that promotion without asking again
4. IF an approval commit fails THEN the system SHALL preserve the changed files in place and report the document as uncommitted and not ready for downstream use
5. WHEN recording `verified` THEN the system SHALL write `{ by: human:<name>, at: <UTC> }` from version-control config when available (omitting `verified` cleanly if unset) or `{ by: process:delivery-autonomous, at: <UTC> }` for autonomous mode
6. WHEN the user asks to save or commit an unapproved spec or plan THEN the system SHALL treat the request as distinct from approval and, if committed, keep `status: draft` with no `verified` or `supersedes` deprecation while stating it remains unapproved
7. The system SHALL NOT attach a `human:` actor to a document no human approved

### R4: Non-binding notes

**User Story:** As a user, I want open questions and investigation findings stored apart from specs and plans, so that useful context survives across sessions without becoming a binding requirement.

#### Acceptance Criteria

1. WHEN recording standalone open questions, decisions, or findings outside workflow reports and handoffs THEN the system SHALL store them as `type: note` documents in the notes folder and never treat them as binding requirements

## Constraints

### C1: Compact OKF v0.2 frontmatter schema

1. Durable `delivery` documents use standard YAML frontmatter following the schema below (`type`, `title`, `description`, and `tags` are required; `status` is required on `spec` and `plan`; optional fields are omitted when empty):

   ```yaml
   ---
   type: spec | plan | handoff | note
   title: "Short title"
   description: "One sentence stating what this covers."
   status: draft | stable | deprecated
   verified: { by: human:<name> | process:delivery-autonomous, at: <UTC> }
   tags: [domain, topic]
   implements: docs/specs/<domain>.md | [docs/specs/<domain>.md, ...]
   supersedes: docs/specs/<replaced>.md | [docs/specs/<replaced>.md, ...]
   references: [docs/specs/<related>.md]
   ---
   ```

2. Paths in `implements`, `supersedes`, and `references` are relative to the repository root with no leading slash.

### C2: Vendored OKF v0.2 reference and offline runtime

1. `delivery` bundles unmodified offline copies of OKF v0.2 `SPEC.md` and `LICENSE.md` as an on-demand reference for fields or edge cases beyond `C1`.
2. The system operates offline using Markdown files and Git or Jujutsu.
