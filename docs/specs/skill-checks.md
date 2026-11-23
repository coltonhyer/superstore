---
type: spec
title: "Skill checks"
description: "Defines fast pre-merge repository verification — shell command and fixture tests, plugin manifest and link invariants, reproducible Markdown linting, and required dual-OS continuous integration."
status: stable
verified: { by: 'human:Colton Hyer', at: 2026-12-13T22:04:05Z }
tags: [agent-skills, verification, continuous-integration]
references: [docs/specs/eval-runner.md]
---

# Skill checks

## Introduction

Fast, repeatable checks validate plugin and documentation changes locally and on
every pull request without running costly multi-host behavioral evaluations.
This spec defines the repository's automated fast verification suite, Markdown
linting, and continuous integration gates.

In this spec, "the system" means the repository's fast verification suite and
continuous integration workflow.

Out of scope:

- Containerized behavioral skill evaluation runner (`docs/specs/eval-runner.md`)
- Linting files under `docs/` or the evaluation notebook
- Contributor PR review checklists or eval-cadence policy

## Requirements

### R1: Automated fast verification suite

**User Story:** As a maintainer, I want every skill shell command, fixture workflow, and plugin packaging invariant verified automatically, so that broken commands or malformed plugins are caught before merge.

#### Acceptance Criteria

1. The system SHALL test every fenced shell block across plugin skills and references non-interactively, failing if any block is untested, waits on standard input, opens an editor, or leaves an obsolete test without a matching command block
2. The system SHALL verify documented document-handling and repository shell workflows against realistic temporary fixtures across Jujutsu and Git scratch repositories
3. The system SHALL verify plugin manifests, marketplace index parity, internal link containment, `SKILL.md` size limits, and unmodified vendored OKF specification integrity
4. The system SHALL verify the evaluation runner's selection, isolation, concurrency, credential hygiene, and interruption logic through offline unit tests

### R2: Reproducible Markdown lint and dual-OS CI

**User Story:** As a maintainer, I want identical Markdown lint rules locally and in required dual-OS continuous integration, so that a local pass predicts a clean pull request merge.

#### Acceptance Criteria

1. The system SHALL lint plugin and root Markdown files, excluding evaluation fixtures and vendored OKF files, with identical rules locally and in continuous integration
2. The system SHALL run the full verification suite (including Jujutsu tests without skips) and Markdown lint across both Linux and macOS on every pull request to `main` with read-only permissions, requiring both platforms to pass before merge
