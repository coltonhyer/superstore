# Delivery

Take a change from a request to finished local work. Agree on requirements, keep
short living specs, plan when the change is large enough to need it, then build,
verify, and review the result. Specs, plans, handoffs, and notes are Markdown
files in your repository, so later sessions can find them.

## Install

### Codex

```sh
codex plugin add delivery@superstore
```

### Claude Code

```sh
claude plugin install delivery@superstore --scope user
```

### Antigravity

```sh
agy plugin install https://github.com/coltonhyer/superstore/tree/main/plugins/delivery
```

No build step or runtime dependency is required, and the skills work offline. Use
a Git or Jujutsu repository. No other plugin is required. Independent review
works best on a host that can start subagents or fresh sessions. See
[Review](#review) for what happens without one.

## Use

Ask your agent for the stage you need:

- *"Gather requirements and write a spec for refunds."*
- *"Plan the approved billing spec."*
- *"Implement `docs/specs/billing.md`."*
- *"Verify that this branch does what the billing spec says."*
- *"Review my current changes."*
- *"What did we decide about refunds, and what is still open?"*

## Skills

| Skill | What it is for |
| --- | --- |
| [`writing-specs`](skills/writing-specs/SKILL.md) | Settle requirements for a feature, fix, or existing behavior and turn them into an approved living spec. |
| [`writing-plans`](skills/writing-plans/SKILL.md) | Split a large or risky change into units of work in a reviewed, approved plan. |
| [`executing-changes`](skills/executing-changes/SKILL.md) | Build from approved specs, with or without a plan, then verify, review, and report. |
| [`verifying-changes`](skills/verifying-changes/SKILL.md) | Check an existing change against its intent and report evidence without editing it. |
| [`reviewing-changes`](skills/reviewing-changes/SKILL.md) | Review a change on request and report blocking and non-blocking findings without editing it. |
| [`managing-documents`](skills/managing-documents/SKILL.md) | Find, compare, save, and repair documents, and record notes. |

## Workflow

1. **Requirements.** The agent answers what it can from the repository, asks you
   about choices that affect behavior, and ends with one summary for approval.
2. **Spec.** Each enduring domain has one spec, which is edited in place. It holds
   only what users, callers, and neighboring domains depend on.
3. **Plan, when needed.** Changes that span multiple components or migrations or
   have risky ordering get a plan, and so does any change you ask to have
   planned. Small, self-contained changes go straight to code.
4. **Build.** The agent chooses the order and whether to delegate. It checks each
   unit before building on it, and leaves your unrelated edits alone.
5. **Verify and review.** It traces the whole change against the spec, and then a
   fresh reviewer checks it. You get a summary of the changes, checks, and limits.

The plugin never pushes, opens a pull request, merges, or deploys.

## Approval

By default the agent waits for you to approve the requirements, the spec, and the
plan. Approving a plan does not start the build. You say that separately, or in
the same message. A change that needs no plan starts when you ask for it to be
built and its spec is approved. Asking to preserve, save, or commit a draft does
not approve it.

Approving a spec or plan marks it `stable` and commits that document, along with
any older documents it replaces. The agent does not build from drafts or from
documents with uncommitted edits.

### Unattended runs

To skip the prompts, explicitly authorize an unattended run and say that its
requirements are approved. "Implement this end to end" is not enough. If you
supply a spec or plan from outside the repository, or a committed spec with no
`status` or frontmatter, approve it in the same request. Clean
independent reviews then replace your approval of the spec and plan. The run
halts if a review cannot pass or a required check fails. Choices you would
normally make are listed under `Decisions for review`.

## Review

Specs, plans, and finished changes each get a review by an agent that has not seen
the conversation. Each gets at most three passes before the agent stops and asks
you. The agent may also have a risky unit reviewed partway through a build.

You can ask for a review of any change at any time. It is a single pass that
edits nothing. If the change was written in the same session, a separate agent
reviews it.

If no independent reviewer is available, the agent reviews its own work and says
so. An unattended run halts instead.

## Subagents

On hosts that let an agent choose a subagent's model tier or effort, the skills
size it to the task: low for routine work, balanced for ordinary implementation,
and the strongest permitted for diagnosis, end-to-end verification, and changes
that are hard to reverse. Reviewers get a tier at least as strong as the one that
did the work, and the agent tells you if the host does not allow that.

## Documents

| Type | Default folder |
| --- | --- |
| Specs | `docs/specs/` |
| Plans | `docs/plans/` |
| Handoffs and notes | `docs/notes/` |

Set other folders in your root `AGENTS.md`. Frontmatter follows the Open Knowledge
Format v0.2. An unmodified copy of the [specification](references/okf-spec.md) and
its [license](references/okf-LICENSE.md) are bundled.

### The copied spec

`references/okf-spec.md` is a byte-for-byte copy of OKF v0.2 (`SPEC.md`) from
`https://github.com/GoogleCloudPlatform/open-knowledge-format` at commit
`ad30107c31c06aec8a7d5636e0d1058118604e6f`, and `references/okf-LICENSE.md` is
that commit's Apache 2.0 `LICENSE.md`. The copy works offline and identically on
every host, and it cannot change underneath readers. Nothing here claims that
`docs/` as a whole is an OKF bundle.

To upgrade the copy:

1. Replace `references/okf-spec.md` and `references/okf-LICENSE.md` with
   `SPEC.md` and `LICENSE.md` from the newer upstream commit.
2. Update the commit reference above and the checksums in
   `tests/test_marketplace.py`.
3. Bump Delivery's version in its manifests.

## Validation

Behavioral cases live beside each skill in `evals/evals.json`; Delivery's live
cases are being rebuilt for the 6-skill layout, and Maintenance's cases are
runnable with `--plugin plugins/maintenance`. Structural and runner tests do not
call an agent:

```sh
uv run --with pyyaml==6.0.5 --with markdown-it-py==4.4.0 python3 -m unittest discover -s tests
```

List the live cases, or run one case across the supported hosts:

```sh
python3 scripts/run_skill_evals.py --list
python3 scripts/run_skill_evals.py \
  --plugin plugins/maintenance --skill setting-up-coding-standards --case 1 \
  --host codex --host claude --host agy \
  --output /tmp/skill-evals
```

`--plugin` selects the plugin whose cases run (default `plugins/delivery`) and
may repeat to run several plugins in one run, as long as no skill name is
shared between them. Hosts run side by side, and each host runs up to four of
its cases at once, starting them in case order. A host's first case runs
alone; a later case joins the others only while the host's login stays valid
until ten minutes past the case's worst end, so a token refresh never races
between sessions. A host whose login expiry cannot be read, whose refresh rule
is not confirmed, or that refreshes during a parallel case, falls back to one
case at a time and the run says so.

Live evals are manual release checks, not CI tests. They require Docker and an
active subscription login for each selected provider. Runs use your existing
CLI logins; a refreshed token is written back only if newer. The runner builds
[`evals/Dockerfile`](../../evals/Dockerfile) automatically; the image pins Codex
`0.167.0`, Claude Code `2.1.251`, Antigravity `1.4.0`, and Jujutsu `0.44.0`.

The default subject matrix is Codex `gpt-6.1-terra`, Claude Code
`claude-sonnet-5`, and Antigravity `gemini-3.8-flash-high`, all at high
effort. Per-host `--<host>-model` and `--<host>-effort` flags override it.
These defaults are already mid-tier, so cases that expect the managing agent
to choose a cheaper reviewer or worker only exercise that choice when the
subject runs on the host's strongest model. Judging those cases needs each
host's tier order, which the artifacts do not record. Strongest first, it is
currently `gpt-6.2-astra`, `gpt-6.2-sol`, `gpt-6.1-terra`, `gpt-6-luna` on
Codex and `fable`, `opus`, `sonnet`, `haiku` on Claude Code.
The runner captures evidence and reports operational errors; it does not turn
subjective behavior into an automatic pass/fail score.

Each subject runs as a non-root user in a read-only container with only its
temporary Jujutsu repository and disposable provider state mounted writable.
The adapters disable inherited customizations through Codex's ignore flags,
Claude's `--safe-mode`, and Antigravity's non-inheriting eval agent. The
container remains the filesystem boundary because subject permission checks
are bypassed. Eval definitions, author guidance, the Superstore checkout, and
normal host credentials are not mounted.

Before retaining artifacts, the runner redacts exact credential values; a
detected leak fails the case and discards the workspace. This is
accidental-retention hygiene, not protection from transformed or exfiltrated
credentials.

Every turn retains the event stream, stderr, assistant response, file hashes,
working-copy diff, status, and commits after the fixture baseline. Antigravity
subagent output is not in its event stream, so the runner copies each
subagent's transcript and inter-agent messages from the disposable state into
the turn's provider trace before that state is deleted. Results default to a
temporary directory; use `--output` to keep them at a chosen path.

Codex `gpt-6.1-terra` uses the v2 multi-agent interface, which pinned Codex
`0.167.0` disables by default. The adapter enables v2, keeps its disposable
session state for the case, and leaves reviewer timing to Codex. Codex's JSON
stream omits v2 reviewer provenance, so the runner adds a sanitized trace from
that disposable state before deleting it. This lets a reviewer distinguish
reviewer output received by the managing agent from a spawn or wait status
alone. The adapter also disables Codex's nested command sandbox because the
outer container already supplies the filesystem boundary.

Run, observe, and review behavioral evals from a normal Codex or Claude session
using [`skill-evals`](../../.agents/skills/skill-evals/SKILL.md):

```text
Use $skill-evals to run a case on Codex and review the result.
```

The evaluator reads the complete artifacts and exact skill copies supplied to
the subject after each run. It treats case-author guidance as advisory,
separates hard workflow violations from defensible judgment, and reports
missing evidence or faulty cases instead of forcing a grade.

### Authoring cases

An eval contains a user `prompt`, a concise `expected_output`, and observable
`expectations`. These fields record the author's intent and useful review
questions; they are not exact-answer ground truth. Prefer hard workflow
boundaries and observable artifacts. Leave implementation choices and other
fuzzy judgments to the reviewer.

Put all requirements the user already knows in `prompt`. Use `replies` only
for deliberately unresolved workflow questions and approval steps:

```json
{
  "prompt": "Gather requirements. The only open decision is retention.",
  "replies": ["Retain records for 30 days.", "Approved."]
}
```

Replies are sent in order in the same native agent session. They are fixed on
purpose: if the subject repeats a resolved question or asks an unexpected one,
the harness does not improvise around the error and the criteria can expose it.
Use separate cases for materially different answer branches.

Fixtures use paths relative to the eval directory and repository workspace:

```json
{
  "source": "files/approved-spec.md",
  "target": "docs/specs/approved-spec.md",
  "state": "working"
}
```

`baseline` fixtures are committed before the subject starts. `working`
fixtures are added afterward to represent existing uncommitted work. Add
optional skill names through `skills` only when that case is meant to expose
another skill capability, such as `managing-documents`.
