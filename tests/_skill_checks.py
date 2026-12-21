"""Shared helpers for plugin discovery and SKILL.md validation."""

from __future__ import annotations

import datetime
from pathlib import Path
import re
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]

ALLOWED_FRONTMATTER_KEYS = frozenset(
    {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
)
REQUIRED_FRONTMATTER_KEYS = frozenset({"name", "description"})
MAX_NAME_LENGTH = 64
MAX_DESCRIPTION_LENGTH = 1024
_METADATA_SCALAR_TYPES = (str, int, float, bool, datetime.date)

KEBAB_CASE_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
XML_HTML_TAG_RE = re.compile(
    r"<(?:"
    r"/?[A-Za-z][A-Za-z0-9:._-]*(?:\s(?:[^<>\"']|\"[^\"]*\"|'[^']*')*)?/?"
    r"|!--[\s\S]*?--"
    r"|![A-Za-z\[][^>]*"
    r"|\?[A-Za-z][^>]*"
    r")>"
)


class FrontmatterError(ValueError):
    """Raised when SKILL.md frontmatter violates syntax or contract rules."""


def discover_plugin_dirs(root: Path = ROOT) -> list[Path]:
    """Return sorted direct subdirectories under root/plugins."""
    plugins_root = root / "plugins"
    if not plugins_root.is_dir():
        raise ValueError(f"missing plugins directory: {plugins_root}")
    return sorted(path for path in plugins_root.iterdir() if path.is_dir())


def _is_in_evals(path: Path, base: Path) -> bool:
    return "evals" in path.relative_to(base).parts


def collect_skill_files(plugin_root: Path) -> list[Path]:
    """Return sorted SKILL.md paths for a plugin, skipping evals subtrees."""
    skills_dir = plugin_root / "skills"
    if not skills_dir.is_dir():
        return []
    return sorted(
        path
        for path in skills_dir.rglob("SKILL.md")
        if path.is_file() and not _is_in_evals(path, skills_dir)
    )


def discover_skill_files(root: Path = ROOT) -> list[Path]:
    """Return sorted SKILL.md paths across all plugins in root, skipping evals."""
    return sorted(
        path
        for plugin_dir in discover_plugin_dirs(root)
        for path in collect_skill_files(plugin_dir)
    )


# --- Strict SKILL.md YAML frontmatter parser ---


class _UniqueKeySafeLoader(yaml.SafeLoader):
    """SafeLoader subclass that rejects duplicate and unhashable mapping keys."""

    def construct_mapping(self, node: yaml.MappingNode, deep: bool = False) -> dict[Any, Any]:
        # Skip flatten_mapping so YAML 1.1 `<<` merge keys cannot bypass duplicate/unknown checks.
        mapping: dict[Any, Any] = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            try:
                hash(key)
            except TypeError as exc:
                raise FrontmatterError(
                    f"Line {key_node.start_mark.line + 2}: unhashable key {key!r}"
                ) from exc
            if key in mapping:
                raise FrontmatterError(
                    f"Line {key_node.start_mark.line + 2}: duplicate key {key!r}"
                )
            mapping[key] = self.construct_object(value_node, deep=deep)
        return mapping


def split_frontmatter(text: str) -> tuple[str, str]:
    """Extract raw YAML frontmatter text and non-empty Markdown body."""
    if text.startswith("\ufeff"):
        raise FrontmatterError("SKILL.md must not start with a UTF-8 BOM")
    lines = text.replace("\r\n", "\n").split("\n")
    if not lines or lines[0] == "":
        raise FrontmatterError("SKILL.md must start with '---' on line 1 (no leading blank lines)")
    if lines[0] != "---":
        raise FrontmatterError("SKILL.md must start with '---' on line 1")
    close_idx: int | None = None
    for i in range(1, len(lines)):
        if lines[i] == "...":
            raise FrontmatterError("SKILL.md requires a closing '---' fence, not '...'")
        if lines[i] == "---":
            close_idx = i
            break
    if close_idx is None:
        raise FrontmatterError("SKILL.md is missing a closing '---' fence")
    body = "\n".join(lines[close_idx + 1 :])
    if not body.strip():
        raise FrontmatterError("Markdown body after closing '---' fence must not be empty")
    fm_lines = lines[1:close_idx]
    return ("\n".join(fm_lines) + "\n" if fm_lines else ""), body


def validate_skill_frontmatter(
    data: dict[str, Any], *, expected_name: str | None = None
) -> None:
    """Validate parsed frontmatter against the Agent Skills contract."""
    non_string_keys = [key for key in data if not isinstance(key, str)]
    if non_string_keys:
        raise FrontmatterError(
            f"Frontmatter keys must be strings, got {', '.join(repr(k) for k in non_string_keys)}"
        )
    unknown = sorted(set(data) - ALLOWED_FRONTMATTER_KEYS)
    if unknown:
        raise FrontmatterError(f"Unknown frontmatter key(s): {', '.join(unknown)}")
    missing = sorted(REQUIRED_FRONTMATTER_KEYS - set(data))
    if missing:
        raise FrontmatterError(f"Missing required frontmatter key(s): {', '.join(missing)}")

    name = data["name"]
    if not isinstance(name, str) or not name:
        raise FrontmatterError("'name' must be a non-empty string")
    if len(name) > MAX_NAME_LENGTH:
        raise FrontmatterError(f"'name' exceeds {MAX_NAME_LENGTH} characters ({len(name)})")
    if not KEBAB_CASE_RE.fullmatch(name):
        raise FrontmatterError(f"'name' {name!r} must be kebab-case")
    if expected_name is not None and name != expected_name:
        raise FrontmatterError(
            f"'name' {name!r} must match skill directory name {expected_name!r}"
        )

    description = data["description"]
    if not isinstance(description, str) or not description.strip():
        raise FrontmatterError("'description' must be a non-empty string")
    if len(description) > MAX_DESCRIPTION_LENGTH:
        raise FrontmatterError(
            f"'description' exceeds {MAX_DESCRIPTION_LENGTH} characters ({len(description)})"
        )
    tag = XML_HTML_TAG_RE.search(description)
    if tag is not None:
        raise FrontmatterError(f"'description' must not contain HTML/XML tags (found {tag.group(0)!r})")

    for key in ("license", "compatibility"):
        if key in data and (not isinstance(data[key], str) or not data[key].strip()):
            raise FrontmatterError(f"'{key}' must be a non-empty string")

    if "metadata" in data:
        metadata = data["metadata"]
        if not isinstance(metadata, dict):
            raise FrontmatterError("'metadata' must be a YAML mapping")
        for meta_key, meta_val in metadata.items():
            if not isinstance(meta_key, str) or not meta_key.strip():
                raise FrontmatterError("'metadata' keys must be non-empty strings")
            if not isinstance(meta_val, _METADATA_SCALAR_TYPES):
                raise FrontmatterError(f"'metadata.{meta_key}' must be a scalar value")

    if "allowed-tools" in data:
        tools = data["allowed-tools"]
        if isinstance(tools, str):
            if not tools.strip():
                raise FrontmatterError("'allowed-tools' string must not be empty")
        elif isinstance(tools, list):
            for idx, item in enumerate(tools):
                if not isinstance(item, str) or not item.strip():
                    raise FrontmatterError(f"'allowed-tools[{idx}]' must be a non-empty string")
        else:
            raise FrontmatterError(
                "'allowed-tools' must be a list of strings or a non-empty string"
            )


def parse_skill_frontmatter(text: str, *, expected_name: str | None = None) -> dict[str, Any]:
    """Parse and validate SKILL.md text, returning its frontmatter dict."""
    fm_text, _ = split_frontmatter(text)
    try:
        data = yaml.load(fm_text, Loader=_UniqueKeySafeLoader)
    except yaml.YAMLError as exc:
        raise FrontmatterError(f"Invalid YAML frontmatter: {exc}") from exc
    if data is None:
        data = {}
    if not isinstance(data, dict):
        raise FrontmatterError(
            f"Frontmatter must be a YAML mapping, got {type(data).__name__}"
        )
    validate_skill_frontmatter(data, expected_name=expected_name)
    return data


def parse_skill_file(path: Path) -> dict[str, Any]:
    """Read a SKILL.md file and validate its frontmatter."""
    return parse_skill_frontmatter(
        path.read_text(encoding="utf-8"), expected_name=path.parent.name
    )
