# Review

Four **workflow gates** use these rules: a spec before promotion, a plan before
promotion, a finished implementation before it is reported ready, and an optional
checkpoint during implementation. A **standalone review**, one the user asks for
outside those workflows, uses them too, except where a section says otherwise.

## Terms

- **Independent review:** a review by a distinct reviewer, such as a subagent or
  a new session, that has none of the author's conversation history and returns
  usable findings or says explicitly that it found none. An agent type that
  inherits this conversation (often called a fork) is not independent.
- **Self-review:** the author reviewing their own work. It counts only under
  "When no reviewer is available".
- **Blocking:** the finding makes the work wrong. It is a correctness defect, a
  missing requirement or scope gap, a false claim about code or docs, a broken
  caller or consumer, a leftover shim, or a test that mocks away or skips the
  changed behavior. Everything else is **Non-blocking**.
- **Leftover shim:** an alias, re-export, or wrapper that keeps an old name or
  path working after a move, rename, or removal. It is **transitional**, and not
  a defect, only if the approved intent keeps it or a unit not built yet needs it.
- **Clean review:** a pass in which no Blocking finding holds and no question
  about what the user wants stays open. A question closes when the user answers it
  or, in an unattended run, when you record a choice under the autonomous rules.
  If closing it takes no edit, the same pass can still be clean.
- **Material edit:** one that changes observable behavior or scope.
- **Reviewed draft:** a draft whose current text had a clean review, independent
  or a disclosed self-review, with no material edit since.

## When a document needs a pass

Every spec, plan, or revision proposed for approval needs a clean review before
promotion. With the user present, skip the review in two cases:

- Nothing material has changed since the text was last approved or had a clean
  review.
- The user explicitly approves a reviewed draft. An edit they name while
  approving is part of that approval. If it is not material, make it and promote.

Neither case covers an edit that fixes a Blocking finding or answers a reviewer's
question. That edit always needs another pass.

If the user approves a draft that is not a reviewed draft, or names a material
edit while approving, make any edit they named and review the result. Then
promote it without asking again, unless the review leads to a material edit they
have not approved. Take the user's word that a draft had a clean review, but a
material edit made since then still means a new one. If neither the user nor the
conversation says it had one, treat it as not reviewed.

## Checkpoint during implementation

After a unit that sets a shared contract, runs a migration, or is otherwise risky,
you may have the completed units reviewed before other work builds on them. This is
optional. Do not run one after every unit, and never let one replace the review of
the finished change.

Once you start one, it is a gate like the others, so fix what holds before
starting work that depends on those units. Tell the reviewer which units are
complete, and that unbuilt later work, callers not updated yet, and transitional
shims are not defects.

## Choose the reviewer

Whenever an independent review is required and the host can launch a subagent or
fresh session, dispatch a distinct reviewer with parent conversation history
disabled (for example, do not fork or inherit prior turns) rather than reviewing
the work yourself. Fall back to self-review only under "When no reviewer is
available".

If the host lets you select a subagent's model tier or effort, choose a strong
one that at least matches what produced the work under review. If the host forces
a lower one, use it and say so when you report the outcome. That is not a reason
to halt or to review the work yourself.

## Brief the reviewer

Give the reviewer these and nothing about your reasoning or the verdict you
expect:

- the document path, or the exact change to review
- the approved intent: the requirements summary, specs, plan, and change checks
- for a revised, merged, or split spec, the last approved version of every
  affected spec, so that behavior dropped without approval shows up
- the definitions of Blocking, Non-blocking, and leftover shim above
- the checks below that apply
- these limits: do not modify repository files or commit; run formatters,
  snapshot tests, and generators only in a mode that rewrites nothing; report
  behavior or scope beyond what was approved

For a spec or plan:

- Check claims about existing code and callers against the repository. Do not
  report new target behavior as a defect because the code lacks it yet.

For code and user-facing documentation:

- Read every changed file, not only the diff.
- Find the callers and consumers of what changed. For each symbol that was moved,
  renamed, or removed, search the repository for uses of the old name and for
  leftover shims.
- Compare each claim in edited documentation with the code behind it.
- Read the tests that apply to the changed behavior. Report any that mock it
  away, skip it, or would pass without the change.

Ask for this result:

```text
Blocking | <file:line or section> | <what is wrong> | <evidence>
Non-blocking | <file:line or section> | <suggestion> | <evidence>
Question | <file:line or section> | <what the user must decide> | <why it is unclear>
Verdict: clean | blocking findings | open questions
```

## Act on findings

Check each finding against the repository and the approved intent. You may reject
one only by citing evidence from the repository, the user's request, or the
recorded requirements that refutes it. Downgrading Blocking to Non-blocking is a
rejection too.

A standalone review ends there: report the findings and change nothing. At a
workflow gate:

- **A Blocking finding that holds:** fix every instance of that kind of defect,
  not only the one cited, then run another pass.
- **A Non-blocking finding:** optional. Neither the finding nor a non-material
  edit you make for it needs another pass, even in an unattended run. If acting on
  it would be a material edit, leave it and report it, or make the edit and run
  another pass.
- **A question about what the user wants:** ask. In an unattended run, follow the
  autonomous rules. If the answer leads to an edit, run another pass.

Use a new reviewer for each pass, or another self-review if none is available.

Do not add prose to a spec or plan only to satisfy a reviewer. Report findings
and what you did about them in the conversation or a report, never inside the
document under review.

## Scope beyond what was approved

At a workflow gate, raise any added behavior or scope with the user before keeping
it. In an unattended run, follow the autonomous rules. Remove an addition that
conflicts with the approved requirements or is unnecessary. Tests, documentation,
and other support work that changes no behavior can stay.

## Limit the passes

Each workflow gate gets at most three passes. If the second is not clean, stop
patching and reconsider the approach that keeps producing blockers before the
third. If the third is not clean, halt and give the user the open findings and
questions. Do not run a fourth unless the user directs it. A reply that approves
the work, names a fix, or answers a question directs one more pass if it leads to
an edit, so do not ask again. Approval with no edit does not clear a Blocking
finding that holds. Say what is still open and offer to fix it.

A material edit that the user asks for on their own initiative starts a new count.
An edit that fixes a finding or answers a reviewer's question does not.

## When no reviewer is available

This applies when a reviewer cannot run, fails, or returns nothing usable. A
reviewer that is still running has not failed. Wait for it to finish. Do not fall
back or halt because it is slow.

- **With the user present:** review the work yourself against the same brief,
  within the same pass limit at a workflow gate. Say in the approval request,
  summary, or report that it was a self-review, not an independent one. If you
  cannot complete that either, halt and tell the user.
- **In an unattended run:** halt. A self-review does not count.
