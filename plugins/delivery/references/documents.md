# Delivery documents

Rules every `delivery` skill shares for specs, plans, handoffs, and notes. They
are Markdown files with Open Knowledge Format (OKF) frontmatter, versioned in
the user's repository with Git or Jujutsu. If the repository has a `.jj`
directory, use Jujutsu even when `.git` exists too.

## Frontmatter

`type`, `title`, `description`, and `tags` are required everywhere, and
`status` on specs and plans. Leave out any other field that would be empty.

```yaml
---
type: spec | plan | handoff | note
title: "Short title"
description: "One sentence stating what this covers."
status: draft | stable | deprecated
verified: { by: 'human:<name>' | process:delivery-autonomous, at: <UTC> }
tags: [domain, topic]
implements: docs/specs/<domain>.md | [docs/specs/<domain>.md, ...]
supersedes: docs/specs/<replaced>.md | [docs/specs/<replaced>.md, ...]
references: [docs/specs/<related>.md]
---
```

- Frontmatter paths are relative to the repository root with no leading slash.
  Links in the body are ordinary Markdown links, relative to the file.
- The `description` is how later runs find the document, because there is no
  index. Never create `index.md` or `log.md`, even though the OKF spec allows
  them.

## Location

Use the path the user named. Otherwise use the folder that root `AGENTS.md` or
another existing host file (such as `CLAUDE.md`) sets, and otherwise
`docs/specs/` for specs, `docs/plans/` for plans, and `docs/notes/` for handoffs
and notes.

## Status

A `spec`, `handoff`, or `note` is **current** when its `status` is `stable` or
absent; a `plan` is **current** only when its `status` is `stable`. Read the
value from the frontmatter at the top of the file, because a body can hold
example frontmatter that a text search also matches.

- `draft`: not approved. Creating or revising a spec or plan sets
  `status: draft` and removes `verified` until the new text is approved.
- `deprecated`: retired. Skip it when searching unless the user asks for history.
- Any other value: not approved. Report it.

The **last approved version** of a document is its newest committed version that
was current. Once a draft revision has been saved, that version is in history
and not in the latest commit.

## Building from a document

Check this before planning or implementing from a spec or plan. Use the first
row that matches. In Jujutsu, a file that `jj diff` lists counts as uncommitted.

| Input | Use it? |
| --- | --- |
| Repository file that is uncommitted or has uncommitted edits | No |
| Repository spec or plan whose `status` is `draft`, `deprecated`, or an unknown value | No |
| Repository plan with no `status` | No |
| Repository spec with no `status` or no frontmatter | Only once the user explicitly approves it |
| Spec or plan that is not a repository file | Only once the user explicitly approves it |
| Repository spec or plan with `status: stable` | Yes |

On a "No", stop and return the document to the skill that owns it:
`writing-specs` for a spec, `writing-plans` for a plan. The user saying a draft
is approved does not make it usable as it stands. It lets the owning skill
finish the remaining review, promotion, and commit, after which it is usable.

A request that only names or pastes a document does not approve it. One that
says the document is approved does, so do not ask again.

## Approval

**Explicit approval** is the user saying, in any words, that the requirements
summary, spec, or plan they were shown is approved. These are not approval:

- a request to preserve, save, or commit it
- approval of something else, such as the requirements behind a spec
- silence, or an answer to a question about it

Approval covers the text the user saw plus any edit they named while approving.
Any other material change (one to observable behavior or scope) needs approval
again. Never ask again for approval the user has already given.

## Promotion

Promote a spec or plan only when it has a clean review, or is exempt from one,
under the review rules, and has explicit approval. An authorized unattended run
replaces the approval as its own rules describe.

1. Set `status: stable`.
2. Record `verified`. For a human approval, use the approver's name from
   version-control configuration (`user.name`). If it is unset or prints empty,
   leave `verified` out; never guess a name. Put the whole value in single quotes
   and double any `'` in the name, as in `by: 'human:O''Neil, Sam'`, because
   punctuation such as `,`, `:`, `#`, `[`, `]`, `{`, or `}` in an unquoted name
   breaks the YAML. If an unattended run promotes text that no human
   approved, use `process:delivery-autonomous`. Never record `human:` for a
   document no human approved. Take `at` from the system clock, as in
   `2026-06-25T09:00:00Z`.
3. If the document has `supersedes`, set `status: deprecated` in each target
   and change nothing else there. When a split replaces one target with several
   documents, wait until all of them are `stable`, including any agreed part not
   written yet. Ignore a target path that does not exist. Leave a target with no
   frontmatter unchanged and report it.
4. Commit exactly the document and the targets it retired. The approval covers
   this commit, so do not ask for another.

If the commit fails, leave the changed files as they are, report that the
document is uncommitted and not ready to plan or build from, and stop.

## Committing only these files

Other edits in the working copy belong to the user. In Git, stage the paths
first, because a new file is otherwise unknown to `git commit`, and repeat them
on the commit so that anything else already staged stays out:

```sh
git add -- docs/specs/billing.md docs/specs/invoices.md
git commit -m "docs: approve billing spec" -- docs/specs/billing.md docs/specs/invoices.md
```

In Jujutsu, use `jj split`. `jj commit` with paths drops the description the user
gave their own change:

```sh
jj split -m "docs: approve billing spec" docs/specs/billing.md docs/specs/invoices.md
```

`jj split` exits successfully with an empty commit when a path matches nothing,
so confirm that the new commit lists exactly the files you meant. If it does not,
treat the commit as failed.

## Saving an unapproved document

When the user asks to preserve, save, or commit a spec or plan they have not
approved, keep `status: draft`, add no `verified`, and do not touch its
`supersedes` targets. Commit it only if they asked for a commit. Say where it
stands, including that it is still unapproved. If the commit fails, leave the file
in place and say so.
