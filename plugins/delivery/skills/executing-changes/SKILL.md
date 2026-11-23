---
name: executing-changes
description: Implement an approved spec or plan locally, then verify it, have it reviewed, and report the result. Use when asked to build, implement, or resume an approved change, including a small one that goes straight from spec to code without a plan.
---

# Executing Changes

Read [document rules](../../references/documents.md) first.

Every approval below waits for the user, unless the user, an authorized
orchestrator, or run configuration explicitly authorized an unattended run. In
that case, read [autonomous mode](../../references/autonomous.md) first. "Implement
this end to end", "take this spec to code", and requests to preserve, save, or
commit a document do not authorize one.

## Before changing code

1. Check every spec, and the plan if there is one, against "Building from a
   document" in the document rules. If no spec covers the behavior to build, stop
   and settle it through `writing-specs` first.
2. Decide whether a plan is needed. It is when the change spans multiple
   components or migrations, has risky ordering, or the user asks for one. Use the
   approved plan, or stop and get one through `writing-plans`. Otherwise build
   directly from the specs and carry the change checks to final verification. If
   the requirements were settled in another session, look for a note that holds
   the checks. If something refers to checks you cannot find, ask the user, or halt
   in an unattended run. If nothing does, go on and report that none were supplied.
3. Make sure you may start. With a plan, the user must say to build it once it is
   written (unless an authorized unattended run includes building). Neither
   approving the plan nor the request that led to it is enough. Without a plan, a
   request to build the change is enough, even one made before the spec was
   approved. Approving the spec is not such a request.
4. Note which edits are already in the working copy. Apart from earlier work on
   this same change, they belong to the user: leave them alone and keep them out
   of your commits.

## Implement

Order, exploration, commit grouping, and delegation are up to you, within any
commit rules the repository or user sets. These limits always apply:

- **The spec wins** over a plan that conflicts with it. Build what the spec says
  and report the conflict. The plan needs no revision for it.
- **Otherwise, needing a different spec or plan pauses the work it affects.**
  Return the document to its owning skill, and resume that work once the revision
  is approved and committed. Choosing another order or technique needs no
  revision. Changing a deliverable, a completion check, or observable behavior
  does.
- **Fix a defect that was there before** only when it blocks this change or the
  user authorizes it. If the fix changes observable behavior, get the user's
  decision first. Report any other defect you find and leave it alone.
- **Parallel work needs separate files.** Lockfiles, generated files, and shared
  registries count. When a delegate fails or stalls, inspect what it left behind,
  then retry, finish the work yourself, or escalate. Never drop the work silently.
- **Check a unit before building on it.** A unit is one from the plan or any
  subtask you delegated. Before starting work that depends on it, confirm that it
  delivers what it should and that its own checks pass, and fix what fails. A
  delegate's report is a claim, so look at the result yourself.
- **Size what you delegate.** Read
  [delegation rules](../../references/delegation.md) before handing a subagent any
  work other than a review.
- **Finish locally.** Do not push, open a pull or merge request, merge, or deploy.

After a unit that sets a shared contract, runs a migration, or is otherwise risky,
you may get a checkpoint review before building on it. Read "Checkpoint during
implementation" in the [review rules](../../references/review.md) first. It is
optional, and most units do not need one.

If you cannot finish, stop, leave the work in place, and report what blocked it and
what remains. Do not call it complete.

## Finish

1. Read [verification rules](../../references/verification.md) and verify the
   whole change against its specs, completion checks, and change checks.
2. Read [review rules](../../references/review.md) and have the whole change
   reviewed under them: code, tests, and changed documentation, against the
   approved intent. Checkpoint reviews do not replace this one.
3. Fix what holds. Rerun every check the fix affects before the next review pass,
   because its earlier result is now stale.
4. Write the handoff if one is due, as described below.
5. Report to the user, using the summary below. Call the change ready only when
   every required check passed on the final state, the last review was clean with
   nothing material changed after it, and any handoff is committed. Otherwise, say
   exactly what is missing.

### Handoff

Write one `type: handoff` document in the notes folder when you finish a
substantial multi-part change or an unattended run, or when the user asks for a
durable record. Use the summary's sections as its body. List repository specs in
`implements` and the plan in `references`. Name specs or plans from outside the
repository in the body, as the user identified them.

Commit the handoff by itself, as "Committing only these files" in the document
rules describes. It records the finished change, so it needs no new verification
or review. If that commit fails, leave the note in place and report the failure
(and in an unattended run, record the blocker in that handoff without claiming
readiness).

### Summary

Leave out sections with nothing in them:

```markdown
## <Change>: <ready, or blocked by ...>

**Changed:** <what is different, which specs and plan it implements, and whether it is committed>
**Checks:** <each check and its result>
**Review:** <outcome, and whether it was independent or a self-review>
**Existing defects fixed:** <defect and reason>
**Known limits:** <what does not work or was not covered>
```

After an unattended run, add the two decision sections from the autonomous rules.
