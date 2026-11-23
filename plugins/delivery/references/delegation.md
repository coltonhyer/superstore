# Delegating subtasks

These rules size every delegated task except a review. The review rules cover
reviewers.

If the host lets you select a subagent's model tier or effort, set it to the risk
of the task. Do not let the subagent inherit yours by default.

| Task | Tier or effort |
| --- | --- |
| **Routine:** bounded lookups, mechanical edits, running test or check commands you spell out | Low |
| **Ordinary:** standard implementation and writing tests | Balanced |
| **High-risk:** diagnosis, end-to-end verification of behavior, and changes that are hard to reverse, such as authentication, secrets, migrations, or public contracts | The strongest permitted |

When a task fits more than one row, use the one with the higher risk: a mechanical
edit to a migration is high-risk. If the user or host limits the choice, use the
closest option allowed.
