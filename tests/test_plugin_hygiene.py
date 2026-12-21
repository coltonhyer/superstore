"""Plugin packaging hygiene checks and helper self-tests."""

from collections import deque
import fnmatch
import os
from pathlib import Path
import re
import tempfile
import unittest

from tests._skill_checks import (
    ROOT,
    VENDORED_DOCUMENTS,
    collect_reference_files,
    collect_skill_files,
    discover_plugin_dirs,
    extract_relative_link_targets,
    find_link_issues,
)


ALLOWED_SKILL_ENTRIES = frozenset({"SKILL.md", "references", "scripts", "assets", "evals"})
DEV_ARTIFACT_PATTERNS = (
    "CREATION-LOG.md",
    "test-*.md",
    "test_*.py",
    "*_test.py",
    ".DS_Store",
    "*.bak",
    "*.orig",
    "*.swp",
    "__pycache__",
)
# Only unambiguous removed v0.2 delivery skill names (bare words like
# `requirements`, `specs`, `plans`, or `library` can appear in normal docs/YAML).
STALE_DELIVERY_SKILL_RE = re.compile(
    r"(?<![A-Za-z0-9-])"
    r"(?:implementing-plans|subagent-execution|reviewing-implementation)"
    r"(?![A-Za-z0-9-])"
    r"|skills/(?:requirements|specs|plans|library)(?![A-Za-z0-9_-])"
)


def find_orphan_references(plugin_root: Path) -> list[str]:
    """Return plugin-relative reference paths unreachable from README.md or SKILL.md."""
    all_references = collect_reference_files(plugin_root, include_vendored=True)
    if not all_references:
        return []

    plugin_resolved = plugin_root.resolve()
    seeds: list[Path] = []
    readme = plugin_root / "README.md"
    if readme.is_file():
        seeds.append(readme.resolve())
    seeds.extend(path.resolve() for path in collect_skill_files(plugin_root))

    visited: set[Path] = set(seeds)
    queue: deque[Path] = deque(seeds)
    while queue:
        doc = queue.popleft()
        if doc.name in VENDORED_DOCUMENTS:
            continue
        text = doc.read_text(encoding="utf-8")
        for _, path_part in extract_relative_link_targets(text):
            if path_part.startswith("/"):
                continue
            target = (doc.parent / path_part).resolve()
            if (
                target in visited
                or not target.is_file()
                or not target.is_relative_to(plugin_resolved)
            ):
                continue
            visited.add(target)
            if target.suffix.lower() == ".md":
                queue.append(target)

    return [
        ref.relative_to(plugin_root).as_posix()
        for ref in all_references
        if ref.resolve() not in visited
    ]


def is_dev_artifact(name: str) -> bool:
    """Return whether a file or directory name matches known dev artifacts."""
    return any(fnmatch.fnmatchcase(name, pattern) for pattern in DEV_ARTIFACT_PATTERNS)


def find_stray_plugin_entries(plugin_root: Path) -> list[str]:
    """Return dev artifacts or unexpected skill entries inside a plugin tree."""
    findings: list[str] = []
    reported: set[Path] = set()

    for dirpath, dirnames, filenames in os.walk(plugin_root):
        dir_path = Path(dirpath)
        kept_dirs: list[str] = []
        for dirname in sorted(dirnames):
            if dirname == "evals":
                continue
            candidate = dir_path / dirname
            if is_dev_artifact(dirname):
                findings.append(
                    f"dev artifact directory: {candidate.relative_to(plugin_root).as_posix()}"
                )
                reported.add(candidate)
                continue
            kept_dirs.append(dirname)
        dirnames[:] = kept_dirs
        for filename in sorted(filenames):
            if is_dev_artifact(filename):
                candidate = dir_path / filename
                findings.append(
                    f"dev artifact file: {candidate.relative_to(plugin_root).as_posix()}"
                )
                reported.add(candidate)

    skills_dir = plugin_root / "skills"
    if skills_dir.is_dir():
        for entry in sorted(skills_dir.iterdir()):
            if not entry.is_dir():
                if entry not in reported:
                    findings.append(
                        f"unexpected entry in skills/: {entry.relative_to(plugin_root).as_posix()}"
                    )
                continue
            if entry.name == "evals":
                continue
            for child in sorted(entry.iterdir()):
                if child not in reported and child.name not in ALLOWED_SKILL_ENTRIES:
                    findings.append(
                        f"unexpected entry in skills/{entry.name}: "
                        f"{child.relative_to(plugin_root).as_posix()}"
                    )
    return findings


def find_stale_delivery_skill_names(delivery_root: Path) -> list[str]:
    """Return line hits for removed v0.2 delivery skill names in non-vendored files."""
    if not delivery_root.is_dir():
        return []
    findings: list[str] = []
    for path in sorted(delivery_root.rglob("*")):
        if not path.is_file() or path.name in VENDORED_DOCUMENTS:
            continue
        rel = path.relative_to(delivery_root)
        if "evals" in rel.parts:
            continue
        if path.suffix.lower() not in {".md", ".json"}:
            continue
        rel_path = rel.as_posix()
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for match in STALE_DELIVERY_SKILL_RE.finditer(line):
                findings.append(f"{rel_path}:{lineno}: stale v0.2 skill name {match.group(0)!r}")
    return findings


class RepositoryPluginHygieneTests(unittest.TestCase):
    """Repository-wide hygiene checks across published plugins."""

    def test_zero_orphan_references(self):
        plugins = discover_plugin_dirs(ROOT)
        self.assertTrue(plugins)
        for plugin_root in plugins:
            with self.subTest(plugin=plugin_root.name):
                self.assertEqual(find_orphan_references(plugin_root), [])

    def test_relative_links_are_contained_and_valid(self):
        plugins = discover_plugin_dirs(ROOT)
        self.assertTrue(plugins)
        for plugin_root in plugins:
            with self.subTest(plugin=plugin_root.name):
                self.assertEqual(find_link_issues(plugin_root), [])

    def test_no_stray_or_dev_files(self):
        plugins = discover_plugin_dirs(ROOT)
        self.assertTrue(plugins)
        for plugin_root in plugins:
            with self.subTest(plugin=plugin_root.name):
                self.assertEqual(find_stray_plugin_entries(plugin_root), [])

    def test_delivery_has_no_stale_v02_skill_names(self):
        self.assertEqual(find_stale_delivery_skill_names(ROOT / "plugins/delivery"), [])


class PluginHygieneHelperTests(unittest.TestCase):
    """Self-tests for plugin hygiene validators using temporary directories."""

    @staticmethod
    def _write(path: Path, content: str) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def test_orphan_detection_catches_self_links_and_unreachable_cycles(self):
        with tempfile.TemporaryDirectory() as tmp:
            plugin = Path(tmp) / "plugins/demo"
            self._write(plugin / "README.md", "# Demo\n\nSee [used](references/used.md).\n")
            self._write(plugin / "references/used.md", "# Used\n\nSee [chain](chained.md).\n")
            self._write(plugin / "references/chained.md", "# Chained\n")
            self._write(plugin / "references/code-linked.md", "# Code-linked\n")
            self._write(plugin / "references/ref-linked.md", "# Ref-linked\n")
            self._write(plugin / "references/guide (v2).md", "# Encoded\n")
            self._write(plugin / "references/guide(v2).md", "# Escaped\n")
            self._write(plugin / "references/next-line.md", "# Next line\n")
            self._write(plugin / "references/orphan.md", "# Orphan\n\n[self](orphan.md)\n")
            self._write(plugin / "references/cycle-a.md", "# A\n\n[b](cycle-b.md)\n")
            self._write(plugin / "references/cycle-b.md", "# B\n\n[a](cycle-a.md)\n")
            self._write(
                plugin / "skills/alpha/SKILL.md",
                "# Alpha\n\n"
                "[`code-ref`](../../references/code-linked.md)\n"
                "[encoded](../../references/guide%20%28v2%29.md)\n"
                r"[escaped](../../references/guide\(v2\).md)" + "\n"
                "See [ref-doc][r] and [next][nl].\n\n"
                "[r]: ../../references/ref-linked.md\n"
                "[nl]:\n  ../../references/next-line.md\n\n"
                "`[inline](references/skill-orphan.md)`\n"
                "```markdown\n[fenced](references/skill-orphan.md)\n```\n",
            )
            self._write(plugin / "skills/alpha/references/skill-orphan.md", "# Skill orphan\n")

            self.assertEqual(
                find_orphan_references(plugin),
                [
                    "references/cycle-a.md",
                    "references/cycle-b.md",
                    "references/orphan.md",
                    "skills/alpha/references/skill-orphan.md",
                ],
            )

    def test_link_checks_ignore_fenced_and_inline_code_but_catch_bad_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            self._write(repo / "README.md", "# Root\n")
            plugin = repo / "plugins/demo"
            self._write(plugin / "references/guide.md", "# Guide\n")
            self._write(plugin / "references/guide (v2).md", "# Guide v2\n")
            self._write(plugin / "references/guide(v2).md", "# Guide v2 escaped\n")
            self._write(plugin / "references/next-line.md", "# Next line\n")
            self._write(
                plugin / "skills/alpha/SKILL.md",
                "---\nname: alpha\ndescription: Ignore [fm](missing.md).\n---\n\n"
                "# Alpha\n\n"
                "Read [guide](../../references/guide.md#intro).\n"
                "Encoded [guide](../../references/guide%20%28v2%29.md#s1) and ![](../../references/guide.md).\n"
                r"Escaped [guide](../../references/guide\(v2\).md)." + "\n"
                "Code label [`guide`](../../references/guide.md?plain=1#intro).\n"
                'Titled [guide](../../references/guide.md "Title (v2)") '
                "and [paren](../../references/guide.md (Guide Title)) "
                "and [apos](../../references/guide.md (Author's guide)).\n"
                r"Escaped [step \[1\]](../../references/guide.md)." + "\n"
                "Ref link [ref][r] and [next][nl]. Text[^2].\n\n"
                "[r]: ../../references/guide.md\n"
                "[nl]:\n  ../../references/next-line.md\n"
                "[^1]: Footnote explaining the workflow.\n"
                "[^2]: Footnote.\n"
                "[NOTE]: Keep this section updated.\n"
                "[status]: `draft` | `stable`\n\n"
                "Inline `[fake](missing.md)` and `` `[nested](../../../README.md)` `` are ignored.\n\n"
                "    [indented](missing.md)\n\n"
                "```markdown\n[fenced](missing.md)\n```\n"
                "~~~text\n[tilde](../../../README.md)\n~~~\n",
            )
            self.assertEqual(find_link_issues(plugin), [])

            self._write(
                plugin / "skills/alpha/SKILL.md",
                "# Alpha\n\n"
                "[escape](../../../README.md) and [missing](references/nope.md)\n"
                "[`code-broken`](references/code-nope.md)\n"
                r"[step \[1\]](references/escaped-nope.md)" + "\n"
                "[![badge](../../references/guide.md)](../../../README.md)\n"
                "[](references/empty-label-nope.md) and ![](assets/missing.png)\n"
                "[encoded-escape](%2e%2e/%2e%2e/%2e%2e/README.md)\n"
                "[reentry](../../../demo/references/guide.md)\n"
                "[escape-paren](../../../README.md (don't allow))\n\n"
                "[bad]: ../../../README.md\n"
                "[bad-next]:\n  ../../../README.md\n",
            )
            issues = find_link_issues(plugin)
            self.assertEqual(len(issues), 12, issues)
            self.assertEqual(sum("escapes plugin root" in item for item in issues), 7, issues)
            for missing in (
                "references/nope.md",
                "references/code-nope.md",
                "references/escaped-nope.md",
                "references/empty-label-nope.md",
                "assets/missing.png",
            ):
                self.assertTrue(any(missing in item for item in issues), issues)

    def test_stray_dev_files_and_unexpected_skill_entries_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            plugin = Path(tmp) / "plugins/demo"
            self._write(plugin / "README.md", "# Demo\n")
            self._write(plugin / "plugin.json", "{}\n")
            self._write(plugin / ".claude-plugin/plugin.json", "{}\n")
            self._write(plugin / ".codex-plugin/plugin.json", "{}\n")
            self._write(plugin / ".DS_Store", "root junk\n")
            self._write(plugin / "CREATION-LOG.md", "root log\n")
            self._write(plugin / "skills/stray.md", "stray top-level skill file\n")
            self._write(plugin / "skills/evals", "stray file named evals\n")
            self._write(plugin / "skills/audit/SKILL.md", "# Audit\n")
            self._write(plugin / "skills/audit/evals/files/test_fixture.py", "pass\n")
            self._write(plugin / "skills/audit/CREATION-LOG.md", "log\n")
            self._write(plugin / "skills/audit/scripts/test_check.py", "x\n")
            self._write(plugin / "skills/audit/notes/extra.md", "stray\n")
            self._write(plugin / "references/.DS_Store", "junk\n")
            self._write(plugin / "references/draft.bak", "bak\n")

            findings = find_stray_plugin_entries(plugin)
            joined = "\n".join(findings)
            for expected in (
                "dev artifact file: .DS_Store",
                "dev artifact file: CREATION-LOG.md",
                "skills/stray.md",
                "skills/evals",
                "skills/audit/CREATION-LOG.md",
                "test_check.py",
                "skills/audit/notes",
                "references/.DS_Store",
                "draft.bak",
            ):
                self.assertIn(expected, joined)
            self.assertEqual(
                sum("skills/audit/CREATION-LOG.md" in item for item in findings),
                1,
            )
            for ignored in (
                "test_fixture.py",
                "README.md",
                "plugin.json",
                ".claude-plugin",
                ".codex-plugin",
            ):
                self.assertNotIn(ignored, joined)

    def test_stale_v02_delivery_skill_names_avoid_false_positives(self):
        with tempfile.TemporaryDirectory() as tmp:
            delivery = Path(tmp) / "plugins/delivery"
            self._write(
                delivery / "references/okf-spec.md",
                "implementing-plans skills/plans/SKILL.md\n",
            )
            self._write(
                delivery / "skills/writing-specs/evals/case.md",
                "Old: implementing-plans, skills/plans.\n",
            )
            self._write(
                delivery / "skills/writing-specs/SKILL.md",
                "# Writing Specs\n\nFolders: `requirements`, `specs`, `plans`, and `library`.\n",
            )
            self.assertEqual(find_stale_delivery_skill_names(delivery), [])

            self._write(
                delivery / "skills/writing-specs/SKILL.md",
                "Old: implementing-plans, subagent-execution, reviewing-implementation, "
                "skills/requirements, skills/specs, skills/plans, skills/library.\n",
            )
            joined = "\n".join(find_stale_delivery_skill_names(delivery))
            self.assertNotIn("evals/case.md", joined)
            for expected in (
                "implementing-plans",
                "subagent-execution",
                "reviewing-implementation",
                "skills/requirements",
                "skills/specs",
                "skills/plans",
                "skills/library",
            ):
                self.assertIn(expected, joined)


if __name__ == "__main__":
    unittest.main()
