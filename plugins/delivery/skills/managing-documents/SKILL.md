---
name: managing-documents
description: Find, read, compare, save, or repair a repository's specs, plans, handoffs, and notes, and record open questions, decisions, or findings as notes. Use when asked what was specified, decided, or left open, how a document changed, or to keep something for later.
---

# Managing Documents

Read [document rules](../../references/documents.md) first. They set the
frontmatter, folders, statuses, approval, and commits. Before handing a subagent
any of the work, read [delegation rules](../../references/delegation.md).

Read the bundled [OKF v0.2 specification](../../references/okf-spec.md) only for a
field or case the document rules do not cover, such as `sources` or
`stale_after`. Where the two differ, the document rules win.

To change what a spec or plan says, use `writing-specs` or `writing-plans`.

## Find

Search frontmatter first (`type`, `status`, `description`, and `tags`), then read
the bodies that match. Give the path and status of each document you rely on.
Label a draft as unapproved, and do not answer "what must this do" from a draft, a
note, or a deprecated document as if it were settled.

## Compare

Name both versions as `path@revision`. In Jujutsu, use a commit ID, because a
change ID can point to different content later. Unless the user says otherwise,
compare with the last approved version.

Report differences in meaning: behavior added, changed, or dropped. Call out
dropped behavior even when it looks like cleanup.

## Record a note

Put an open question, decision, or finding that belongs to no workflow report or
handoff in a `type: note` document. Say what is known, what is open, and where the
evidence is. A note never binds anyone. To make its content a requirement, take it
through `writing-specs`.

## Repair frontmatter

Correct malformed or missing fields without changing what the document says. A
repair is not a revision, so keep the existing `status` and `verified`. Never set
`status: stable` or add `verified`, because only promotion does that.

- A spec with no `status` is current. Leave the field out and mention it.
- A spec or plan with an unknown status, or a plan with none, is not approved. Set
  `draft`, remove any `verified`, and say that the skill that owns it can take it
  through approval.

Tell the user that a repaired spec or plan cannot be built from until the repair
is committed.
