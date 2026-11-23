# Verification

Establish what the change does now. The author's summary, the plan, and earlier
results are claims to check, not evidence.

While verifying, do not edit implementation code and do not commit. Run
formatters, snapshot tests, and generators in their check mode, because their
default mode often rewrites the files under test.

## Gather evidence

1. Read the actual diff and the current state of the files, including
   uncommitted ones.
2. Take each acceptance criterion the change affects and each change check, and
   trace it from the real entry point, through the changed code, to the result a
   user or caller sees. Include the edge cases it names or implies.
3. Find the callers and consumers of everything that changed, including those
   outside the diff, and check that they still work.
4. Exercise the behavior for real wherever possible: run the command, send the
   request, load the migrated data. Unit tests support this and do not replace it.

A green test proves little when it mocks the changed path, would also pass
without the change, or belongs to a run that collected no tests.

## Classify results

- **Passed:** shown by evidence gathered on the current state.
- **Failed:** the evidence contradicts the intent.
- **Stale:** something the check covers was edited after it ran. Run it again, or
  report it as stale.
- **Not verified:** it could not run, or the intent or scope was incomplete. Name
  the exact gap. This never counts as a pass.

## Report

```markdown
State inspected: <revision, plus any uncommitted files>
Intent: <spec paths, plan, and change checks>

| Check | Result | Evidence |
| --- | --- | --- |
| <`spec-slug:R1.2` or change check> | <passed, failed, stale, or not verified> | <command and its output, or the path traced> |

Not covered: <gaps and their reasons, or "nothing">
```

Claim only what the table supports.
