---
type: spec
title: "Superstore plugin marketplace"
description: "Defines the published plugins, delivered capability domains, multi-host distribution parity, and packaging isolation boundaries of the Superstore marketplace."
status: stable
verified: { by: 'human:Colton Hyer', at: 2026-12-13T22:04:05Z }
tags: [marketplace, plugin-packaging, agent-skills]
references: [docs/specs/okf-documents.md, docs/specs/specifications.md, docs/specs/review-loop.md, docs/specs/plan-execution.md, docs/specs/autonomous-execution.md, docs/specs/maintenance-coding-standards.md, docs/specs/reviewing-coding-standards.md, docs/specs/skill-checks.md, docs/specs/eval-runner.md]
---

# Superstore plugin marketplace

## Introduction

Superstore is a multi-host plugin marketplace that packages repository workflow
capabilities into standalone plugins. This spec defines the external marketplace
catalog, which capability spec domains each plugin delivers, distribution parity
across supported hosts, and plugin isolation boundaries.

In this spec, "the system" means the Superstore marketplace and its published
plugin packages.

Out of scope:

- Behavioral rules of the delivered capability domains (`docs/specs/okf-documents.md`, `docs/specs/specifications.md`, `docs/specs/review-loop.md`, `docs/specs/plan-execution.md`, `docs/specs/autonomous-execution.md`, `docs/specs/maintenance-coding-standards.md`, and `docs/specs/reviewing-coding-standards.md`)
- Internal skill decomposition, naming, and directory layouts
- Automated pre-merge verification, manifest and link checks, Markdown lint, and CI (`docs/specs/skill-checks.md`)
- Containerized behavioral skill evaluations (`docs/specs/eval-runner.md`)
- Contributor release policy

## Requirements

### R1: Published catalog and delivered domains

**User Story:** As a user, I want a clear catalog of standalone plugins mapped to distinct workflow domains, so that I can discover and install only the capabilities I need.

#### Acceptance Criteria

1. The system SHALL publish only the plugins mapped under `C1` under unique names within the `superstore` marketplace identity.
2. The system SHALL NOT package the repository root as a plugin.
3. Each published plugin SHALL deliver the capability domains mapped to it under `C1`, leaving internal skill decomposition and naming unconstrained.

### R2: Multi-host distribution parity

**User Story:** As a user on any supported coding-agent host, I want equivalent plugin discovery and installability, so that I receive the same plugins and capabilities regardless of host.

#### Acceptance Criteria

1. The system SHALL expose the identical set of published plugins and package sources across all supported marketplace catalogs (`C1`).
2. Each published plugin SHALL provide host metadata and installation documentation for every supported host (`C1`).
3. Each published plugin SHALL keep its plugin name, description, and release version synchronized across every supported host manifest that declares them.

### R3: Plugin self-containment and isolation

**User Story:** As a user or host installer, I want each plugin to be self-contained and independent, so that I can install either plugin alone or both together without missing dependencies or skill collisions.

#### Acceptance Criteria

1. Each published plugin SHALL keep all runtime instructions and links within them contained inside its own package boundary without depending on another plugin, repository-root files, or repository test and evaluation suites.
2. Each published plugin SHALL install and operate standalone with no external build step or runtime dependency beyond Markdown, host capabilities, and repository tooling named in its capability specs.
3. WHILE multiple Superstore plugins are installed in the same host environment, the system SHALL keep public skill names disjoint across plugins so no skill collision occurs.

## Constraints

### C1: Published plugins and supported hosts

1. Each published plugin delivers the sibling capability domains mapped below:

   | Plugin | Delivered capability domains |
   | --- | --- |
   | `delivery` | OKF documents (`docs/specs/okf-documents.md`), living specs (`docs/specs/specifications.md`), review loops (`docs/specs/review-loop.md`), planning and execution (`docs/specs/plan-execution.md`), and autonomous execution (`docs/specs/autonomous-execution.md`) |
   | `maintenance` | Coding-standards setup (`docs/specs/maintenance-coding-standards.md`) and coding-standards audits (`docs/specs/reviewing-coding-standards.md`) |

2. Supported host distribution targets and published surfaces are:

   | Host | Published distribution |
   | --- | --- |
   | Codex | Marketplace catalog and per-plugin manifest |
   | Claude Code | Marketplace catalog and per-plugin manifest |
   | Antigravity | Per-plugin manifest (direct install only) |
