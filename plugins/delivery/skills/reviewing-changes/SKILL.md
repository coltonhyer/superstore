---
name: reviewing-changes
description: Review code, documentation, a spec, or a plan for defects and report Blocking and Non-blocking findings without editing anything. Use when asked to review a branch, commit, pull request, file, or the current changes outside a spec, plan, or implementation run. Not for a coding-standards audit, or for proving that a change meets its spec.
---

# Reviewing Changes

Make one pass over the change and report what you find. Do not modify repository
files, commit, or run another pass. The user decides what happens next. If they
also asked for fixes, report the review first and treat the fixes as separate
work.

Read [review rules](../../references/review.md) first. They define Blocking and
Non-blocking, what to check, and the result format.

1. **Pin the change.** Use the one the user named, and ask if the name fits more
   than one. If they named none, use the uncommitted edits, including new files.
   If there are none, use the commits the current branch or Jujutsu stack adds to
   its base, and if there are none of those either, ask. Read other revisions
   without switching the user's checkout.
2. **Pin the intent.** Use the specs, plan, or request the user names, or else the
   specs whose domain the change touches. If one is `draft` or `deprecated`, say
   in the report that it is not approved. If there is no written intent, use what
   the user and the change itself say it is for, and report that.
3. **Choose who reviews.** If any of the change was written in this session, or you
   cannot tell, send it to an independent reviewer with the brief from the review
   rules. Otherwise you may review it yourself against that brief. Before handing
   a subagent part of the work, such as a search or a test run, read
   [delegation rules](../../references/delegation.md).
4. **Check the findings** as the review rules describe. If you reject one from an
   independent reviewer, say so in the report and give the evidence.

If no independent reviewer is available for a change written here, follow "When no
reviewer is available" in the review rules.

## Report

```markdown
**Reviewed:** <revision, range, or uncommitted files>
**Intent:** <specs, plan, or request, and whether it is approved>
**Reviewer:** <independent, this session (which did not write the change), or self-review and why; any limit the host put on tier or effort>

- **Blocking:** `<file:line>` <what is wrong>. Evidence: <what shows it>
- **Non-blocking:** `<file:line>` <suggestion>. Evidence: <what shows it>
- **Question:** `<file:line>` <what the user must decide, and why it is unclear>

<"No blockers found." when nothing is Blocking>
```
