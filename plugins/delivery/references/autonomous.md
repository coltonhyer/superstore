# Autonomous mode

Use these rules only for a run that the user, an authorized orchestrator, or run
configuration explicitly allowed to finish without approval prompts. The
authorization covers that run alone.

## What replaces each approval

| Gate | In an unattended run |
| --- | --- |
| Requirements, before drafting a spec or a material revision | Nothing replaces it. The user must already have explicitly approved them. Halt if they are missing, unapproved, contradictory, or incomplete. |
| Planning or building from a committed repository spec with no `status` or no frontmatter, or from a spec or plan outside the repository | Nothing replaces it. Halt unless the user explicitly approved that document up front. |
| New or revised spec or plan | A clean independent review. Then promote and commit it with `verified` by `process:delivery-autonomous` (or `human:<name>` when the user approved its current text). |
| Permission to start implementing | The run's authorization, if the request includes building. Continue once the spec, and the plan if there is one, is promoted and committed. A run asked only for a spec or plan ends with a completion handoff without starting implementation. |

Permission to run unattended does not approve the requirements. They are approved
only if the request says they are or the user approved them earlier. Planning or
building from a spec that is already `stable` and committed, or that the user
explicitly approved up front as the table describes, needs no such approval.

## Material choices

A choice is **material** when it changes delivered behavior, anything a caller
can see, or scope beyond tests and documentation (even if it looks minor). When
a skill asks for the user's decision on a material choice, take the lowest-risk
option that satisfies the approved requirements: preserve existing external
behavior outside the change, avoid irreversible commitments, and leave out
unrequested scope.

## Halting

Autonomous mode never waives review, verification, or document gates. Continue
when a skill sends work to another skill (such as `writing-plans`). When
something fails, first follow any steps the skill gives for fixing or retrying
it. Halt if the failure remains, or at any other stop that the rules above do
not cover. When a run halts, leave drafts as `draft`, uncommitted promotions,
uncommitted handoffs, and failed edits in place, do not claim readiness, and
record the blocker in the handoff and final response below.

## Reporting choices

Write one `type: handoff` document in the notes folder at the end of every
unattended run — committed by itself under "Committing only these files" in
[document rules](documents.md) when the run finishes (including a spec-only or
plan-only run), uncommitted when it halts (updating an existing uncommitted
handoff for this run rather than creating a second). If committing a completion
handoff fails, halt without claiming readiness, leave the note uncommitted in
place, and record the blocker in that handoff and your final response.

Cite relevant or implemented specs and any plan by repository path (or name
external ones in the body), summarize applicable checks run and results, review
outcomes, incidental pre-existing fixes, and known limits, and include both
sections below in that handoff and in your final response. List every material
choice under `Decisions for review` and consequential routine choices under
`Tactical decisions`; leave out any section with nothing in it.

```markdown
## Decisions for review

### <The question that needed the user>

- Options: <what was possible>
- Choice: <what was done>
- Reason: <why this satisfies the requirements with the least risk>
- Evidence: <requirement, path, or check>

## Tactical decisions

- <routine choice that mattered>: <evidence>
```
