---
name: writing-plans
description: Write a reviewed implementation plan from approved specs. Use when asked to plan a change, or before building one that spans multiple components or migrations or has risky ordering. A small, self-contained change does not need a plan unless the user asks for one.
---

# Writing Plans

A plan splits one substantial change into units of work, with the result each one
must produce. The implementing agent chooses the steps.

Read [document rules](../../references/documents.md) first, and
[review rules](../../references/review.md) before the review. Before handing a
subagent any other work, read
[delegation rules](../../references/delegation.md).

Every approval below waits for the user, unless the user, an authorized
orchestrator, or run configuration explicitly authorized an unattended run. In
that case, read [autonomous mode](../../references/autonomous.md) first. "Implement
this end to end", "take this spec to code", and requests to preserve, save, or
commit a document do not authorize one.

## Check the inputs

Check every spec against "Building from a document" in the document rules. Collect
the change checks from the requirements or spec work. If those happened in another
session, look for a note that holds them. If something refers to checks you cannot
find, ask the user, or halt in an unattended run. If nothing does, go on and say
so when you ask for approval.

If the specs leave a question about observable behavior open, take it back to
`writing-specs`. Do not settle it in the plan.

## Write the plan

Cover one change that can be integrated on its own, and write separate plans for
separate changes. Read the code the plan will touch, because a wrong claim about
existing code is the usual reason a plan fails review.

```markdown
---
type: plan
title: "<Change>"
description: "<One sentence stating what this plan delivers.>"
status: draft
tags: [<domain>]
implements: docs/specs/<domain>.md
---

# <Change>

## Motivation

<Why this change is needed now.>

## Approach

<The overall design, and why the units are ordered this way.>

## Units of work

### 1. <Unit>

- **Delivers:** <a result someone can observe>
- **Depends on:** <earlier units, or "nothing">
- **Files and constraints:** <relevant paths, contracts, and limits>

## Completion checks

- <Check>: <how to run it and the expected result>
```

- `implements` takes repository paths only. Name a spec from outside the
  repository in the body, by the identity the user gave it.
- The completion checks must cover every change check you were given.
- Leave out checkboxes, status columns, and progress notes. A plan does not
  record execution, and editing an approved plan makes it uncommitted, which
  blocks building from it.
- Leave out line-by-line steps and code the implementer can work out.

## Review, approve, and promote

Have the plan reviewed against its specs and change checks, then ask for approval
with the path and the review outcome. Once approved, promote and commit it under
the document rules.

Approving a plan does not authorize building it. Start `executing-changes` only
when the user separately says to (or when an authorized unattended run includes
building). One message can do both, as in "approved, go ahead and build it".
