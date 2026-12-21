"""Shared helpers for plugin discovery, link checks, and SKILL.md validation."""

from __future__ import annotations

import datetime
from pathlib import Path
import re
from typing import Any
from urllib.parse import unquote, urlsplit

from markdown_it import MarkdownIt
import yaml


ROOT = Path(__file__).resolve().parents[1]
VENDORED_DOCUMENTS = frozenset({"okf-spec.md", "okf-LICENSE.md"})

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
_MARKDOWN_PARSER = MarkdownIt("commonmark")


class FrontmatterError(ValueError):
    """Raised when SKILL.md frontmatter violates syntax or contract rules."""


def discover_plugin_dirs(root: Path = ROOT) -> list[Path]:
    """Return sorted direct subdirectories under root/plugins."""
    plugins_root = root / "plugins"
    if not plugins_root.is_dir():
        raise ValueError(f"missing plugins directory: {plugins_root}")
    return sorted(path for path in plugins_root.iterdir() if path.is_dir())


def discover_skill_files(root: Path = ROOT) -> list[Path]:
    """Return sorted SKILL.md paths across all plugins in root, skipping evals."""
    return sorted(
        path
        for plugin_dir in discover_plugin_dirs(root)
        for path in collect_skill_files(plugin_dir)
    )


class _MarkdownReferences(dict[str, dict[str, Any]]):
    """Reference map that skips footnotes and tracks which definitions were used."""

    def __init__(self) -> None:
        super().__init__()
        self.used: set[str] = set()

    def __setitem__(self, key: str, value: dict[str, Any]) -> None:
        # CommonMark has no footnote syntax, so single-word `[^1]: note` parses as a ref def.
        if key.startswith("^"):
            return
        super().__setitem__(key, value)

    def get(self, key: str, default: Any = None) -> Any:
        value = super().get(key, default)
        if value is not default:
            self.used.add(key)
        return value


def _strip_optional_frontmatter(text: str) -> str:
    """Drop a leading YAML frontmatter block when present so prose parsing ignores it."""
    normalized = text.replace("\r\n", "\n")
    lines = normalized.split("\n")
    if not lines or lines[0] != "---":
        return normalized
    for idx in range(1, len(lines)):
        if lines[idx] == "---":
            try:
                data = yaml.safe_load("\n".join(lines[1:idx]))
            except yaml.YAMLError:
                return normalized
            if isinstance(data, dict) and all(isinstance(k, str) for k in data):
                return "\n".join(lines[idx + 1 :])
            return normalized
    return normalized


def _decode_relative_href(href: str) -> str | None:
    """Return a URL-decoded relative path for href, or None for non-relative targets."""
    if not href:
        return None
    parts = urlsplit(href)
    if parts.scheme or parts.netloc:
        return None
    return unquote(parts.path) or None


def extract_relative_link_targets(text: str) -> list[tuple[str, str]]:
    """Return (raw_href, decoded_path) pairs for relative Markdown links outside code."""
    body = _strip_optional_frontmatter(text)
    refs = _MarkdownReferences()
    tokens = _MARKDOWN_PARSER.parse(body, {"references": refs})

    hrefs: list[str] = []

    def walk(nodes: list[Any]) -> None:
        for token in nodes:
            if token.type == "link_open":
                href = token.attrGet("href")
                if isinstance(href, str):
                    hrefs.append(href)
            elif token.type == "image":
                src = token.attrGet("src")
                if isinstance(src, str):
                    hrefs.append(src)
            if token.children:
                walk(token.children)

    walk(tokens)
    for key, ref in refs.items():
        if key not in refs.used:
            href = ref.get("href")
            if isinstance(href, str):
                hrefs.append(href)

    targets: list[tuple[str, str]] = []
    for href in hrefs:
        path_part = _decode_relative_href(href)
        if path_part is not None:
            targets.append((href, path_part))
    return targets


def path_exits_root_lexically(base_dir: Path, root: Path, raw_rel: str) -> bool:
    """Return True if raw_rel traverses above root even if it later re-enters root."""
    depth = len(base_dir.resolve().relative_to(root.resolve()).parts)
    for part in re.split(r"[/\\]", raw_rel):
        if part in {"", "."}:
            continue
        if part == "..":
            depth -= 1
            if depth < 0:
                return True
        else:
            depth += 1
    return False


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


def collect_reference_files(
    plugin_root: Path, *, include_vendored: bool = True
) -> list[Path]:
    """Return sorted reference Markdown files at plugin and skill level."""
    found: list[Path] = []
    plugin_refs = plugin_root / "references"
    if plugin_refs.is_dir():
        found.extend(
            path
            for path in plugin_refs.rglob("*.md")
            if path.is_file() and not _is_in_evals(path, plugin_root)
        )
    skills_dir = plugin_root / "skills"
    if skills_dir.is_dir():
        for skill_dir in sorted(skills_dir.iterdir()):
            if not skill_dir.is_dir() or skill_dir.name == "evals":
                continue
            skill_refs = skill_dir / "references"
            if skill_refs.is_dir():
                found.extend(
                    path
                    for path in skill_refs.rglob("*.md")
                    if path.is_file() and not _is_in_evals(path, plugin_root)
                )
    if not include_vendored:
        found = [path for path in found if path.name not in VENDORED_DOCUMENTS]
    return sorted(set(found))


def find_link_issues(
    plugin_root: Path, *, documents: list[Path] | None = None
) -> list[str]:
    """Return broken or escaping relative links for documents inside plugin_root."""
    plugin_resolved = plugin_root.resolve()
    if documents is None:
        documents = [
            *collect_skill_files(plugin_root),
            *collect_reference_files(plugin_root, include_vendored=False),
        ]
    issues: list[str] = []
    for doc in documents:
        rel_doc = doc.relative_to(plugin_root).as_posix()
        text = doc.read_text(encoding="utf-8")
        for raw_target, path_part in extract_relative_link_targets(text):
            if path_part.startswith("/"):
                issues.append(f"{rel_doc}: absolute link {raw_target!r} escapes plugin root")
                continue
            target_resolved = (doc.parent / path_part).resolve()
            if (
                path_exits_root_lexically(doc.parent, plugin_resolved, path_part)
                or target_resolved == plugin_resolved
                or not target_resolved.is_relative_to(plugin_resolved)
            ):
                issues.append(f"{rel_doc}: link {raw_target!r} escapes plugin root")
            elif not target_resolved.is_file():
                issues.append(
                    f"{rel_doc}: link {raw_target!r} does not resolve to an existing file"
                )
    return issues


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
