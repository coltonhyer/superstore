---
name: verifying-changes
description: Check whether an existing change does what its spec, plan, or request says, and report current evidence without editing it. Use when asked to verify, confirm, or prove that a change works or is finished, outside an implementation run. To look for defects in a change, use reviewing-changes.
---

# Verifying Changes

Report what is true of the change now. Do not fix what you find and do not commit
anything. The user decides what happens next.

1. **Pin the change.** Identify the exact revision, range, or working-copy edits.
   If the request fits more than one, ask. To run a revision that is not checked
   out, use a separate worktree or workspace so the user's edits neither move nor
   leak into the result.
2. **Pin the intent.** Use the specs, plan, and change checks the user names, or
   the specs whose domain the change touches. If one is `draft` or `deprecated`,
   say in the report that the change was checked against text that is not
   approved. If there is no written intent, use the user's description and say so.
3. **Verify.** Follow [verification rules](../../references/verification.md),
   including the report format. Before handing a subagent any of the work, read
   [delegation rules](../../references/delegation.md).

If the intent is incomplete or a check cannot run, finish the checks you can do
and report the gap. Do not say the change works overall while any required check
failed, is stale, or was not verified.
