---
type: spec
title: "Skill evaluation runner"
description: "Defines how the containerized behavioral skill evaluation runner selects cases across plugins, isolates subject runs, protects stored host logins during parallel execution, captures artifacts, and handles interruption."
status: stable
verified: { by: 'human:Colton Hyer', at: 2026-12-13T22:04:05Z }
tags: [agent-skills, skill-evals, verification, credentials, concurrency]
references: [docs/specs/skill-checks.md]
---

# Skill evaluation runner

## Introduction

The behavioral skill evaluation runner executes multi-turn skill scenarios
across supported agent CLIs inside isolated containers and disposable
repositories, protecting stored host logins while capturing artifacts for
post-run grading.

In this spec, "the system" means the evaluation runner CLI and its managed
container execution environment. A "host" is a supported agent CLI (`claude`,
`codex`, or `agy`). A "case" is one evaluation scenario defined for a skill. A
"turn" is one host CLI invocation for an initial prompt or subsequent fixed
reply. A "refreshed login" occurs when a host updates its disposable credential
during a turn. A "confirmed login-refresh rule" is the runner's verified
per-host token-refresh behavior for a supported host CLI.

Out of scope:

- Fast pre-merge checks, unit tests, Markdown lint, and continuous integration (`docs/specs/skill-checks.md`)
- Authoring evaluation cases
- Automated pass or fail scoring of captured subject behavior

## Requirements

### R1: Multi-plugin case selection

**User Story:** As a maintainer, I want to select, filter, and list evaluation cases across one or more plugins without skill collisions, so that targeted or cross-plugin suites run predictably.

#### Acceptance Criteria

1. The system SHALL load evaluation cases from one or more selected plugins, defaulting to the `delivery` plugin when no plugin is specified.
2. IF two distinct selected plugins define cases for the same skill name THEN the system SHALL refuse to run and exit with a nonzero status.
3. WHEN skill or case filters are provided THEN the system SHALL restrict execution to matching cases ordered by skill name and case identifier.
4. WHEN listing mode is requested THEN the system SHALL print each matched case and turn count and exit zero without requiring hosts or containers.
5. The system SHALL make each case's owning plugin's shared references resolvable inside its prepared workspace without adding those references to the subject's skill inventory.
6. WHEN a non-list run specifies no host or matches zero cases THEN the system SHALL exit with a nonzero status before starting container execution.

### R2: Isolated workspace and multi-turn execution

**User Story:** As a maintainer, I want each case executed in an isolated disposable repository and container without leaking grading guidance, so that subject behavior stays clean and reproducible.

#### Acceptance Criteria

1. The system SHALL prepare an isolated disposable Jujutsu and Git workspace for each host and case pair configured with a synthetic non-personal author identity, establishing baseline fixtures before copying uncommitted working fixtures.
2. The system SHALL execute each turn in an isolated per-turn container with a read-only root filesystem, writable disposable workspace and host state, and inherited host user customizations disabled.
3. The system SHALL expose only the active skills, shared references, attached fixtures, seeded credential, and prompt inside the turn container, withholding expected outputs, review expectations, and future replies.
4. The system SHALL inform every subject in its prompt that Jujutsu is in use and list every attached repository fixture.
5. WHEN a case defines follow-up replies THEN the system SHALL pass each reply in order to the resumed host session.
6. IF a prior turn produces no resumable session identifier while replies remain THEN the system SHALL halt the case with an error status.
7. IF a turn times out, exits nonzero, or produces unparsable output THEN the system SHALL record a case error and stop the case's remaining turns.

### R3: Safe parallel scheduling and stored login protection

**User Story:** As a maintainer, I want parallel multi-host evaluation runs never to corrupt or lose my stored host logins, so that suites run quickly without signing me out.

#### Acceptance Criteria

1. The system SHALL execute selected hosts concurrently while starting each host's cases in case order and isolating every concurrent case's container, disposable state, and provenance trace.
2. The system SHALL run each host's first case alone before allowing subsequent cases on that host to overlap within a bounded per-host concurrency limit.
3. The system SHALL overlap a subsequent case on the same host only when the host remains in concurrent mode, its login-refresh rule is confirmed, and its readable stored token stays valid past the case's worst-case duration plus a safety margin.
4. IF a subsequent case fails only the expiry-window check THEN the system SHALL hold it to run alone without switching that host to serial execution for the rest of the run.
5. IF a host's token expiry cannot be read or its login-refresh rule is unconfirmed at run start THEN the system SHALL run that host serially and print an explanatory notice.
6. IF a concurrent case completes with a refreshed login THEN the system SHALL print a warning naming the host to standard error and run all remaining cases on that host serially.
7. WHEN a turn or case finishes with a refreshed login THEN the system SHALL persist the newer credentials atomically without racing concurrent write-backs or overwriting fresher stored state, and record refreshed-login status on the case result.

### R4: Credential hygiene

**User Story:** As a maintainer, I want credentials tightly scoped and redacted on leaks, so that evaluation artifacts never retain secrets.

#### Acceptance Criteria

1. The system SHALL seed only the selected host's stored credential file into disposable state.
2. IF any stored credential value appears in retained turn artifacts or the case workspace THEN the system SHALL redact occurrences in retained artifacts, fail the case, stop further turns, and delete the case workspace.

### R5: Artifacts, summary, and clean interruption

**User Story:** As a maintainer, I want complete per-case artifacts and clean interruption cleanup, so that runs are auditable and never leave orphaned containers or lost credential refreshes.

#### Acceptance Criteria

1. The system SHALL capture per-case results, provenance traces, and turn artifacts under `<output>/<host>/<skill>-<id>/` while printing whole-line progress updates.
2. WHEN a run completes without interruption THEN the system SHALL print the captured count, error count, and wall time, write `<output>/summary.json` ordered by host and case with refreshed-login metadata, and exit zero only when zero errors occurred.
3. WHEN the system receives `SIGINT` or `SIGTERM` THEN the system SHALL stop starting new cases and remove active containers while allowing in-flight credential write-backs and workspace cleanup to finish.
4. WHEN interrupted by `SIGINT` or `SIGTERM` THEN the system SHALL omit writing `<output>/summary.json` and exit nonzero.
