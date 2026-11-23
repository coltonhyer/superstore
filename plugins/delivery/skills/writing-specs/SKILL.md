---
name: writing-specs
description: Turn a feature request, bug fix, or existing behavior into approved requirements and a short living spec. Use when a behavior change needs its requirements gathered or settled, or when asked to write, revise, split, merge, approve, or capture a spec.
---

# Writing Specs

A spec states what the code must do in one enduring domain, such as `billing` or
`search`. It is edited in place as the target changes. It is not a record of one
change.

Read [document rules](../../references/documents.md) before touching a spec file,
and [review rules](../../references/review.md) before the review. Before handing a
subagent any other work, read
[delegation rules](../../references/delegation.md).

Every approval below waits for the user, unless the user, an authorized
orchestrator, or run configuration explicitly authorized an unattended run. In
that case, read [autonomous mode](../../references/autonomous.md) first. "Implement
this end to end", "take this spec to code", and requests to preserve, save, or
commit a document do not authorize one.

Start at the first gate that is still open:

- [ ] The user approved the requirements summary
- [ ] The draft is written and follows the rules below
- [ ] Its review is clean
- [ ] The user approved the spec
- [ ] The spec is promoted and committed

Two cases skip gates:

- **The user explicitly approves a draft.** Its requirements are approved too. If
  the review rules let it skip the review, go to promotion. Otherwise go to the
  review, and get the user's approval before making any
  material change they did not name.
- **The edit changes wording or typos, not behavior or scope.** It needs no
  requirements summary and no approval of one. The review rules say when it can
  skip the review too. Promotion still needs the user to approve the spec.

## Settle the requirements

Features, fixes, and captures of existing behavior all take this path.

- Answer questions about current behavior from the repository before asking the
  user. Search the document folders only if earlier documents plausibly bear on
  the request.
- The user decides anything that changes observable behavior, the work performed
  or skipped, or a trade-off a caller can see. Make internal choices yourself and
  keep a list of them, with what each one traded away.
- When capturing existing code, describe what its users and callers rely on, not
  how it works inside. If a behavior looks like a bug, ask whether the spec
  should keep it.
- If the request spans unrelated domains, propose the split before drafting.

End with one summary and ask the user to approve it:

```markdown
## Requirements: <change>

**Today:** <what happens now, or "Nothing handles this today">
**Change:** <what will be different, or "None, this captures existing behavior">
**Decisions:** <choices the user made>
**Not included:** <nearby work left out>

**Definition of done**

- Lasting: <behavior that stays true after this change>
- Change check: <something to check once, such as "existing rows are migrated">
```

The lasting items become acceptance criteria in the spec. Change checks stay out
of the spec and go to planning, implementation, and verification.

If a current spec already requires the approved behavior and only the code is
wrong, there is nothing to draft. Implementation can start from that spec and the
change checks.

## Choose the file

Compare the behavior with the `description` of each current spec and each draft.
A draft counts here as work in progress, not as approved behavior.

- **A spec or draft owns it:** edit that file. Do not start a second one.
- **Nothing owns it:** create a spec named with a noun for the domain, such as
  `docs/specs/billing.md` rather than `add-refunds.md`. Tell the user why no
  existing spec covers it.
- **Its spec uses an older format:** bring that spec into the current format in
  place, or merge several into one that lists the others in `supersedes`. Leave
  specs the change does not touch as they are.

Keep concepts together when they share invariants, change the same lifecycle, or
cannot be understood apart. Propose a split when each part has its own reason to
change and one sentence can state the boundary. Split or merge only with the
user's agreement, and list the replaced spec in `supersedes` in each replacement.
A file that lives on after the split or merge is revised, not replaced. Never list
it in `supersedes`, because promotion retires everything listed there.

## Write the draft

Include a detail only if it passes the **Rewrite Test**: would a replacement that
changed or dropped it break a user, a caller, a neighboring domain, or a
load-bearing architectural constraint? State exact values that something outside
depends on. Leave tuning knobs, version pins, and internal defaults in the code.

Leave these out unless the user's template or the repository's convention
requires them:

- goals, rejected alternatives, and the story of the change
- open questions; if one must wait for another session, record it in a
  `type: note` document
- `Verification` and `Definition of done` sections

Always leave out implementation paths, line numbers, test names, and code
walkthroughs. A path that is itself part of an external contract can stay.

Refer to a sibling spec by its repository path and one sentence stating the
boundary. Do not repeat its rules or cite its requirement numbers, because both
go stale when it changes.

Follow the user's template if there is one, then the repository's established
spec format. Otherwise use this:

```markdown
---
type: spec
title: "<Domain>"
description: "<One sentence naming the behavior this spec owns.>"
status: draft
tags: [<domain>]
---

# <Domain>

## Introduction

<What this covers, and what "the system" means here.>

Out of scope:

- <Excluded area> <(`docs/specs/<sibling>.md`), only if that spec exists>

## Requirements

### R1: <Short title>

**User Story:** As a <role>, I want <capability>, so that <benefit>.

#### Acceptance Criteria

1. WHEN <trigger> THEN the system SHALL <one observable result>
2. IF <unwanted condition> THEN the system SHALL <one observable result>

## Constraints

### C1: <Short title>

1. <A load-bearing architectural constraint, external contract, or limit>
```

In this format:

- Each criterion is one sentence with one obligation and exactly one `SHALL`. It
  starts with `WHEN … THEN`, `IF … THEN`, `WHILE`, or `WHERE`, or has no
  condition. Its subject is the system or a part of the product a user can see.
- Each requirement has exactly one user story.
- Leave out `Constraints` when it would be empty. What the repository happens to
  configure today is not a constraint unless the user approves it as binding. Put
  exact values and mappings in a table indented under their statement.
- Plans, handoffs, and reviews cite `<spec-slug>:R1.2` or `<spec-slug>:C1.1`. When
  revising, add to the end so that existing numbers keep their meaning, and leave
  the number of a removed `R` or `C` heading unused. Removing a numbered statement
  shifts the ones after it, so when you ask for approval, name the shifted numbers
  and the documents that cite them.

Before review, remove every template comment, unfilled placeholder, and empty
section.

## Review, approve, and promote

Have the draft reviewed against the approved requirements and the last approved
version of every spec it revises, merges, or splits.

Then ask for approval. Give the path, what changed, the review outcome, and the
internal choices you made without asking, with what each traded away. Once
approved, promote and commit the spec under the document rules.

Finish by listing the change checks. If implementation will wait for another
session, offer to keep them in a note. Approving the spec is not a request to
build it. Continue to `writing-plans` or `executing-changes` only if the user has
asked for a plan or a build.
