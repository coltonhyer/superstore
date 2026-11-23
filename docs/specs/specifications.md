---
type: spec
title: "Living specifications"
description: "Defines how the delivery plugin turns approved requirements into short living specifications organized by enduring domain."
status: stable
verified: { by: 'human:Colton Hyer', at: 2026-12-13T22:04:05Z }
tags: [delivery-plugin, specifications, requirements, agent-skills]
references: [docs/specs/okf-documents.md, docs/specs/review-loop.md, docs/specs/plan-execution.md, docs/specs/autonomous-execution.md]
---

# Living specifications

## Introduction

A spec states what the code must do: the target behavior of one enduring
domain. This spec covers how the `delivery` plugin gathers requirements and
scopes, writes, revises, and splits specs. A criterion that asks for the
user's decision or approval describes an interactive run;
`docs/specs/autonomous-execution.md` states what stands in for the user in an
unattended run.

In this spec, "the system" means the `delivery` plugin, and a spec is
"current" when its `status` is `stable` or absent. The Rewrite Test asks
whether a replacement that changed or dropped a detail would break a user, a
caller, a neighboring domain, or a load-bearing architectural constraint,
leaving tuning knobs, version pins, and internal plumbing in code or
configuration. The requirement keyword is `SHALL`. EARS is the Easy Approach to
Requirements Syntax, whose sentence forms are `WHEN … THEN`, `IF … THEN`,
`WHILE`, `WHERE`, and a sentence with no condition.

Out of scope:

- OKF frontmatter schema, folders, statuses, and approval commits (`docs/specs/okf-documents.md`)
- Fresh-context spec review (`docs/specs/review-loop.md`)
- Planning, execution, verification, and handoffs (`docs/specs/plan-execution.md`)
- Bulk migration of older specs
- A drift-report skill
- Subagent tier and effort sizing (`docs/specs/review-loop.md`, `docs/specs/plan-execution.md`)

## Requirements

### R1: One living spec per domain

**User Story:** As a maintainer, I want each domain's behavior kept in one living spec, so that I always know where the current target is written.

#### Acceptance Criteria

1. WHEN a change alters behavior owned by a current spec or an in-progress `draft` spec THEN the system SHALL edit that spec in place and create no new file, except for an agreed split or merge
2. WHEN neither a current spec nor an in-progress `draft` spec's `description` owns the behavior THEN the system SHALL create a new spec whose file name is a noun that names the domain
3. WHEN the system creates a new spec THEN the system SHALL tell the user why no existing spec covers the behavior
4. IF a change does not touch an older spec's domain THEN the system SHALL leave that spec in its existing shape
5. WHEN a change touches the domain of a spec written in an earlier format THEN the system SHALL bring that spec into the current format in place, or merge several such specs into one that names them in `supersedes`

### R2: Splitting a spec

**User Story:** As a maintainer, I want a spec split only along a clean seam, so that related rules stay together and specs do not multiply.

#### Acceptance Criteria

1. WHILE two concepts share invariants, change the same lifecycle, or cannot be understood apart, the system SHALL keep them in one spec
2. WHEN each part of a spec has its own reason to change and the parts meet at a boundary that fits in one sentence THEN the system SHALL propose a split
3. WHEN a spec is split THEN each replacement spec SHALL name the spec it replaces in `supersedes`
4. WHEN a request spans unrelated domains THEN the system SHALL propose the split before drafting

### R3: Choices that belong to the user

**User Story:** As a user, I want every choice that affects what I get to be mine, so that a spec never commits me to behavior I did not approve.

#### Acceptance Criteria

1. WHEN a choice would change observable behavior, the work performed or skipped, or a trade-off a caller can see THEN the system SHALL obtain the user's decision
2. WHEN the system makes an internal choice without asking THEN the system SHALL list that choice and what it traded away when it asks for approval
3. WHEN an unresolved decision must wait across sessions THEN the system SHALL record it in a note rather than inside the spec

### R4: What a spec holds

**User Story:** As a reader, I want a spec to hold only what matters outside the code, so that I can read it quickly and trust that every line is binding.

#### Acceptance Criteria

1. The system SHALL include a detail in a spec only when it passes the Rewrite Test
2. WHEN an external user, caller, neighboring domain, or load-bearing contract depends on an exact value THEN the spec SHALL state that value, leaving tuning knobs, version pins, and internal defaults in code or configuration
3. A spec SHALL NOT contain goals, rejected alternatives, open questions, a `Verification` section, a `Definition of done` section, or the story of a change, unless a user template or repository convention requires that heading
4. A spec SHALL NOT contain internal implementation paths, line numbers, test names, or code walkthroughs, other than frontmatter paths, sibling-spec boundary references, and paths that are part of an external contract
5. WHEN a draft goes to review THEN the draft SHALL contain no template comment, unfilled placeholder, or empty section

### R5: Spec format

**User Story:** As a reader or an agent, I want every spec in one familiar format, so that I can find, cite, and check any requirement without learning a new layout.

#### Acceptance Criteria

1. WHEN the user supplies a template THEN the system SHALL follow that template
2. WHEN the user supplies no template and the repository has its own established spec convention THEN the system SHALL follow that convention
3. WHEN neither a user template nor a repository convention applies THEN the system SHALL write the spec as an `Introduction`, numbered requirements under `Requirements`, and an optional `Constraints` section
4. WHERE the default format applies, each requirement SHALL have a heading of the form `### R<number>: <short title>`, numbered from 1
5. WHERE the default format applies, each requirement SHALL hold exactly one user story in the form `As a <role>, I want <capability>, so that <benefit>`
6. WHERE the default format applies, each requirement SHALL list its acceptance criteria as numbered sentences
7. WHERE the default format applies, each acceptance criterion SHALL be one sentence in EARS form stating one obligation and using the requirement keyword exactly once
8. WHERE the default format applies, the subject of each acceptance criterion SHALL be the system or a part of the product that a user can observe
9. WHERE the default format applies, the `Introduction` SHALL say what the spec covers and what is out of scope, naming by path the sibling spec that owns each excluded area when one exists
10. WHERE the default format applies, the `Constraints` section SHALL hold only load-bearing architectural constraints and external contracts or limits, excluding observed repository configuration or version pins unless explicitly approved as binding
11. WHERE the default format applies, each constraint group under `Constraints` SHALL have a heading of the form `### C<number>: <short title>`, numbered from 1, holding numbered statements and indented tables where exact values or mappings are needed

### R6: Citations and sibling specs

**User Story:** As a planner or reviewer, I want stable references to requirements, so that a plan, note, or finding points clearly at the spec behavior it concerns.

#### Acceptance Criteria

1. Each spec SHALL expose stable requirement and constraint identifiers (`<spec-slug>:R#`, `<spec-slug>:R#.#`, `<spec-slug>:C#`, `<spec-slug>:C#.#`) and section names against its repository path for downstream plans, handoffs, and reviews
2. A spec SHALL refer to a sibling spec by its repository path and a one-sentence statement of the boundary
3. A spec SHALL NOT repeat a sibling spec's rules or cite its requirement numbers

### R7: Requirements intake

**User Story:** As a user, I want one intake for any kind of work, so that features, fixes, and captures of existing behavior all reach a spec the same way.

#### Acceptance Criteria

1. WHEN a user brings a behavioral feature change, a bug fix, or a capture of existing behavior THEN the system SHALL take it through one intake that ends in one summary
2. The summary SHALL keep the whole-change `Definition of done`
3. WHEN the system captures existing code THEN the system SHALL describe its external behavior using the Rewrite Test and not summarize its internals
4. WHEN a whole-change `Definition of done` reaches the spec stage THEN the system SHALL turn its lasting observable criteria into acceptance criteria and pass its change checks to implementation and verification (`docs/specs/plan-execution.md`)
5. WHEN a question about current repository behavior can be answered from the repository THEN the system SHALL answer it from the repository before asking the user
6. WHEN a user brings a change or bug fix THEN the system SHALL include in the summary what happens today, or "nothing handles this today" for a new feature, beside what changes
7. WHILE in interactive mode, the system SHALL obtain explicit user approval of the requirements summary before drafting a material spec change, unless the user explicitly approves a spec draft with an unedited clean review (`docs/specs/review-loop.md`)
8. WHILE gathering requirements, the system SHALL search document folders only when earlier documents are plausibly relevant to the request
