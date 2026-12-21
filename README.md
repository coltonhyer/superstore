# Superstore

Superstore is a marketplace for focused repository workflow plugins.

## Install from the marketplace

### Codex

```sh
codex plugin marketplace add coltonhyer/superstore
codex plugin add <plugin>@superstore
```

### Claude Code

```sh
claude plugin marketplace add coltonhyer/superstore --scope user
claude plugin install <plugin>@superstore --scope user
```

### Antigravity

Antigravity does not support third-party marketplace installation. Install plugins individually using the commands in their documentation.

## Plugins

| Name | Description | Documentation |
| --- | --- | --- |
| `delivery` | Gather requirements, produce reviewed specs and plans, execute verified changes locally, and manage Open Knowledge Format documents in `docs/`. | [README](plugins/delivery/README.md) |
| `maintenance` | Establish approved coding standards and review repositories for violations. | [README](plugins/maintenance/README.md) |

> [!NOTE]
> Make sure you've installed the marketplace before attempting to install any plugin via its documentation instructions

## Layout

```text
.agents/plugins/marketplace.json   # Codex marketplace
.claude-plugin/marketplace.json    # Claude Code marketplace
plugins/
  <plugin>/
    README.md
    .codex-plugin/plugin.json
    .claude-plugin/plugin.json
    plugin.json                    # Antigravity manifest
    ...
  ...
tests/test_marketplace.py
```

## Tests

```sh
uv run --with pyyaml==6.0.5 --with markdown-it-py==4.4.0 python3 -m unittest discover -s tests
```

Delivery also includes live, cross-host behavioral evals. See
[Delivery validation](plugins/delivery/README.md#validation) for the model
matrix, case format, and runner commands.
