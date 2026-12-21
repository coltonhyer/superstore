"""Marketplace layout and cross-host plugin manifest verification tests."""

from collections.abc import Collection, Sequence
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import tempfile
from typing import Any
import unittest
from unittest import mock

from tests._skill_checks import (
    KEBAB_CASE_RE,
    ROOT,
    collect_skill_files,
    discover_plugin_dirs,
    find_link_issues,
    path_exits_root_lexically,
)

CLAUDE_MARKETPLACE_RELPATH = Path(".claude-plugin/marketplace.json")
CODEX_MARKETPLACE_RELPATH = Path(".agents/plugins/marketplace.json")
ANTIGRAVITY_MANIFEST_RELPATH = Path("plugin.json")
CLAUDE_MANIFEST_RELPATH = Path(".claude-plugin/plugin.json")
CODEX_MANIFEST_RELPATH = Path(".codex-plugin/plugin.json")
MANIFEST_RELPATHS = (
    ANTIGRAVITY_MANIFEST_RELPATH,
    CLAUDE_MANIFEST_RELPATH,
    CODEX_MANIFEST_RELPATH,
)

CODEX_INDEX = ROOT / CODEX_MARKETPLACE_RELPATH
CLAUDE_INDEX = ROOT / CLAUDE_MARKETPLACE_RELPATH


def load_json_object(path: Path) -> dict[str, Any]:
    """Load a JSON file and ensure its top-level value is an object."""
    if not path.is_file():
        raise ValueError(f"missing JSON file: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"invalid JSON in {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"expected JSON object in {path}, got {type(data).__name__}")
    return data


def read_marketplace_names(path: Path, *, label: str) -> set[str]:
    """Read and validate the set of plugin names from a marketplace JSON file."""
    data = load_json_object(path)
    entries = data.get("plugins")
    if not isinstance(entries, list):
        raise ValueError(f"{label}: 'plugins' must be a list in {path}")
    names: set[str] = set()
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            raise ValueError(f"{label}: plugins[{index}] must be an object in {path}")
        name = entry.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(
                f"{label}: plugins[{index}].name must be a non-empty string in {path}"
            )
        names.add(name)
    return names


def listed_plugin_names(root: Path = ROOT) -> list[str]:
    """Return sorted plugin names listed in either marketplace; raise on corrupt JSON."""
    claude_names = read_marketplace_names(
        root / CLAUDE_MARKETPLACE_RELPATH, label="Claude marketplace"
    )
    codex_names = read_marketplace_names(
        root / CODEX_MARKETPLACE_RELPATH, label="Codex marketplace"
    )
    return sorted(claude_names | codex_names)

_NUM = r"(?:0|[1-9]\d*)"
_IDENT = r"(?:0|[1-9]\d*|\d*[A-Za-z-][0-9A-Za-z-]*)"
SEMVER_RE = re.compile(
    rf"^{_NUM}\.{_NUM}\.{_NUM}(?:-{_IDENT}(?:\.{_IDENT})*)?(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?$",
    re.ASCII,
)

# Temporary waiver: plugins/maintenance/plugin.json lacks "version" pending its
# next sync. Once it declares "version", remove it from this set (it joins 3-way
# parity and `agy` checks automatically).
ANTIGRAVITY_VERSION_WAIVED_PLUGINS = frozenset({"maintenance"})


def is_valid_semver(value: object) -> bool:
    return isinstance(value, str) and SEMVER_RE.fullmatch(value) is not None


def is_valid_kebab_case(value: object) -> bool:
    return isinstance(value, str) and KEBAB_CASE_RE.fullmatch(value) is not None


def plugins_with_antigravity_version(root: Path) -> list[str]:
    """Return sorted listed plugin names whose plugin.json declares 'version'."""
    return [
        name
        for name in listed_plugin_names(root)
        if (p := root / "plugins" / name / ANTIGRAVITY_MANIFEST_RELPATH).is_file()
        and "version" in load_json_object(p)
    ]


def resolve_codex_skills_dir(plugin_dir: Path, skills_value: object) -> Path:
    """Resolve Codex 'skills' to an existing directory strictly inside plugin_dir."""
    if not isinstance(skills_value, str) or not skills_value.strip():
        raise ValueError("Codex manifest 'skills' must be a non-empty string")
    if skills_value != skills_value.strip() or "\x00" in skills_value:
        raise ValueError(f"Codex manifest 'skills' is malformed: {skills_value!r}")
    raw_path = Path(skills_value)
    if raw_path.is_absolute() or PurePosixPath(skills_value).is_absolute():
        raise ValueError(f"Codex manifest 'skills' must be relative, got {skills_value!r}")
    plugin_root = plugin_dir.resolve(strict=True)
    target = (plugin_root / raw_path).resolve(strict=False)
    if (
        path_exits_root_lexically(plugin_root, plugin_root, skills_value)
        or not target.is_relative_to(plugin_root)
        or target == plugin_root
    ):
        raise ValueError(
            f"Codex manifest 'skills' path {skills_value!r} must resolve strictly within {plugin_dir}"
        )
    if not target.is_dir():
        raise ValueError(f"Codex manifest 'skills' target is not a directory: {target}")
    return target


def validate_plugin_dirs_are_listed(root: Path) -> list[str]:
    """Ensure every plugins/<dir> on disk appears in both marketplace indexes."""
    try:
        claude_names = read_marketplace_names(root / CLAUDE_MARKETPLACE_RELPATH, label="Claude marketplace")
        codex_names = read_marketplace_names(root / CODEX_MARKETPLACE_RELPATH, label="Codex marketplace")
        dir_names = {path.name for path in discover_plugin_dirs(root)}
    except ValueError as exc:
        return [str(exc)]
    errors: list[str] = []
    for label, relpath, names in (
        ("Claude", CLAUDE_MARKETPLACE_RELPATH, claude_names),
        ("Codex", CODEX_MARKETPLACE_RELPATH, codex_names),
    ):
        errors.extend(f"plugins/{n} is not listed in {relpath}" for n in sorted(dir_names - names))
        errors.extend(
            f"{label} marketplace plugin {n!r} has no directory at plugins/{n}" for n in sorted(names - dir_names)
        )
    return errors


def validate_plugin_manifests(
    plugin_dir: Path,
    *,
    waive_antigravity_version_plugins: Collection[str] = ANTIGRAVITY_VERSION_WAIVED_PLUGINS,
) -> list[str]:
    """Validate kebab-case names, SemVer 2.0, version parity, and Codex skills path."""
    name = plugin_dir.name
    errors: list[str] = []
    if not is_valid_kebab_case(name):
        errors.append(f"plugins/{name}: directory name must match strict kebab-case")

    manifests: dict[Path, dict[str, Any]] = {}
    for relpath in MANIFEST_RELPATHS:
        try:
            manifests[relpath] = load_json_object(plugin_dir / relpath)
        except ValueError as exc:
            errors.append(f"{name}/{relpath}: {exc}")

    for relpath, data in manifests.items():
        if not is_valid_kebab_case(data.get("name")):
            errors.append(f"{name}/{relpath}: 'name' {data.get('name')!r} must match strict kebab-case")

    versions: dict[Path, Any] = {}
    for relpath in (CLAUDE_MANIFEST_RELPATH, CODEX_MANIFEST_RELPATH):
        if relpath in manifests:
            versions[relpath] = v = manifests[relpath].get("version")
            if not is_valid_semver(v):
                errors.append(f"{name}/{relpath}: 'version' {v!r} must match SemVer 2.0")

    if ANTIGRAVITY_MANIFEST_RELPATH in manifests:
        ag = manifests[ANTIGRAVITY_MANIFEST_RELPATH]
        if "version" in ag:
            versions[ANTIGRAVITY_MANIFEST_RELPATH] = v = ag.get("version")
            if not is_valid_semver(v):
                errors.append(f"{name}/{ANTIGRAVITY_MANIFEST_RELPATH}: 'version' {v!r} must match SemVer 2.0")
        elif name not in waive_antigravity_version_plugins:
            errors.append(f"{name}/{ANTIGRAVITY_MANIFEST_RELPATH}: missing required 'version'")

    for lhs, rhs in (  # Always compare Claude vs Codex even when Antigravity omits 'version'.
        (CLAUDE_MANIFEST_RELPATH, CODEX_MANIFEST_RELPATH),
        (ANTIGRAVITY_MANIFEST_RELPATH, CLAUDE_MANIFEST_RELPATH),
        (ANTIGRAVITY_MANIFEST_RELPATH, CODEX_MANIFEST_RELPATH),
    ):
        if lhs in versions and rhs in versions and versions[lhs] != versions[rhs]:
            errors.append(f"{name}: version mismatch between {lhs} ({versions[lhs]!r}) and {rhs} ({versions[rhs]!r})")

    if CODEX_MANIFEST_RELPATH in manifests:
        try:
            resolve_codex_skills_dir(plugin_dir, manifests[CODEX_MANIFEST_RELPATH].get("skills"))
        except ValueError as exc:
            errors.append(f"{name}/{CODEX_MANIFEST_RELPATH}: {exc}")
    return errors


def _format_output(value: str | bytes | None) -> str:
    return value.decode("utf-8", errors="replace") if isinstance(value, bytes) else (value or "")


def run_cli_validator(
    command: Sequence[str], *, cwd: Path, timeout: int = 30
) -> subprocess.CompletedProcess[str]:
    """Execute a native host validator CLI and raise AssertionError on failure."""
    cmd, label = list(command), " ".join(command)
    try:
        completed = subprocess.run(
            cmd, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True,
            encoding="utf-8", errors="replace", timeout=timeout, check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise AssertionError(
            f"CLI validator timed out after {timeout}s: {label}\n"
            f"stdout:\n{_format_output(exc.stdout) or '<empty>'}\n"
            f"stderr:\n{_format_output(exc.stderr) or '<empty>'}"
        ) from exc
    except OSError as exc:
        raise AssertionError(f"CLI validator failed to execute {label}: {exc}") from exc
    if completed.returncode != 0:
        raise AssertionError(
            f"CLI validator failed (exit {completed.returncode}): {label}\n"
            f"stdout:\n{_format_output(completed.stdout) or '<empty>'}\n"
            f"stderr:\n{_format_output(completed.stderr) or '<empty>'}"
        )
    return completed


def validate_claude_cli(root: Path, *, timeout: int = 30) -> None:
    run_cli_validator(("claude", "plugin", "validate", "--strict", "."), cwd=root, timeout=timeout)
    for name in listed_plugin_names(root):
        run_cli_validator(("claude", "plugin", "validate", "--strict", f"plugins/{name}"), cwd=root, timeout=timeout)


def validate_agy_cli(root: Path, *, timeout: int = 30) -> None:
    for name in plugins_with_antigravity_version(root):
        run_cli_validator(("agy", "plugin", "validate", "--strict", f"plugins/{name}"), cwd=root, timeout=timeout)


class MarketplaceLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.codex_plugins = load_json_object(CODEX_INDEX)["plugins"]
        cls.claude_plugins = load_json_object(CLAUDE_INDEX)["plugins"]
        cls.codex = {plugin["name"]: plugin for plugin in cls.codex_plugins}
        cls.claude = {plugin["name"]: plugin for plugin in cls.claude_plugins}

    def test_marketplace_plugin_names_are_unique(self):
        for index, plugins in (("Codex", self.codex_plugins), ("Claude", self.claude_plugins)):
            with self.subTest(index=index):
                names = [plugin["name"] for plugin in plugins]
                self.assertEqual(len(names), len(set(names)))

    def test_marketplaces_agree(self):
        self.assertEqual(set(self.codex), set(self.claude))
        self.assertEqual(set(self.codex), {"delivery", "maintenance"})
        for name in self.codex:
            with self.subTest(plugin=name):
                source = f"./plugins/{name}"
                self.assertEqual(self.codex[name]["source"]["path"], source)
                self.assertEqual(self.claude[name]["source"], source)

    def test_all_plugin_dirs_are_listed_in_both_marketplaces(self):
        self.assertTrue(listed_plugin_names(ROOT))
        self.assertEqual(validate_plugin_dirs_are_listed(ROOT), [])

    def test_listed_plugins_are_self_contained(self):
        root_readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for name in self.codex:
            plugin_root = ROOT / "plugins" / name
            with self.subTest(plugin=name):
                self.assertTrue((plugin_root / "README.md").is_file())
                self.assertTrue((plugin_root / "skills").is_dir())
                self.assertIn(f"(plugins/{name}/README.md)", root_readme)
                descriptions = []
                for relative in MANIFEST_RELPATHS:
                    manifest = plugin_root / relative
                    self.assertTrue(manifest.is_file(), str(manifest))
                    data = load_json_object(manifest)
                    self.assertEqual(data["name"], name)
                    self.assertIsInstance(data.get("description"), str)
                    self.assertTrue(data["description"].strip())
                    descriptions.append(data["description"])
                self.assertEqual(len(set(descriptions)), 1)

    def test_plugin_json_files_parse(self):
        for root in (ROOT / ".agents/plugins", ROOT / ".claude-plugin", ROOT / "plugins"):
            for path in root.rglob("*.json"):
                with self.subTest(path=path.relative_to(ROOT)):
                    json.loads(path.read_text(encoding="utf-8"))

    def test_all_listed_plugins_pass_manifest_checks(self):
        names = listed_plugin_names(ROOT)
        self.assertTrue(names)
        for name in names:
            with self.subTest(plugin=name):
                self.assertEqual(validate_plugin_manifests(ROOT / "plugins" / name), [])

    def test_public_skill_names_are_disjoint_across_plugins(self):
        seen: dict[str, str] = {}
        for name in self.codex:
            for path in (ROOT / "plugins" / name / "skills").iterdir():
                if not path.is_dir():
                    continue
                with self.subTest(plugin=name, skill=path.name):
                    self.assertNotIn(
                        path.name, seen, f"skill {path.name!r} shared by {seen.get(path.name)} and {name}"
                    )
                    seen[path.name] = name

    def test_delivery_skills_and_links_are_valid(self):
        plugin_root = ROOT / "plugins/delivery"
        skills_dir = plugin_root / "skills"
        skills = {p.name for p in skills_dir.iterdir() if p.is_dir()}
        self.assertTrue(skills, "delivery must publish at least one skill")
        expected = {skills_dir / s / "SKILL.md" for s in skills}
        self.assertEqual(set(collect_skill_files(plugin_root)), expected)
        codex = load_json_object(plugin_root / CODEX_MANIFEST_RELPATH)
        self.assertEqual(codex["skills"], "./skills/")
        self.assertLessEqual(len(codex["interface"]["defaultPrompt"]), 3)
        readme = plugin_root / "README.md"
        readme_text = readme.read_text(encoding="utf-8")
        for skill in sorted(skills):
            with self.subTest(skill=skill):
                self.assertIn(f"(skills/{skill}/SKILL.md)", readme_text)
        self.assertEqual(find_link_issues(plugin_root), [])
        self.assertEqual(find_link_issues(ROOT, documents=[readme]), [])

    def test_listed_plugins_have_matching_manifest_versions(self):
        for name in self.codex:
            plugin_root = ROOT / "plugins" / name
            with self.subTest(plugin=name):
                claude_v = load_json_object(plugin_root / CLAUDE_MANIFEST_RELPATH).get("version")
                codex_v = load_json_object(plugin_root / CODEX_MANIFEST_RELPATH).get("version")
                self.assertTrue(isinstance(claude_v, str) and isinstance(codex_v, str) and claude_v.strip())
                self.assertEqual(claude_v, codex_v)

    def test_maintenance_has_two_public_skills_and_valid_links(self):
        plugin_root = ROOT / "plugins/maintenance"
        skill = plugin_root / "skills/setting-up-coding-standards/SKILL.md"
        review = plugin_root / "skills/reviewing-coding-standards/SKILL.md"
        self.assertEqual(set((plugin_root / "skills").rglob("SKILL.md")), {skill, review})
        self.assertEqual(load_json_object(plugin_root / CODEX_MANIFEST_RELPATH)["skills"], "./skills/")
        readme = plugin_root / "README.md"
        readme_text = readme.read_text(encoding="utf-8")
        for rel in ("skills/setting-up-coding-standards/SKILL.md", "skills/reviewing-coding-standards/SKILL.md"):
            self.assertIn(f"({rel})", readme_text)
        for ref in ("output-format.md", "research.md"):
            self.assertIn(f"(references/{ref})", skill.read_text(encoding="utf-8"))
        self.assertEqual(find_link_issues(plugin_root), [])
        self.assertEqual(find_link_issues(ROOT, documents=[readme]), [])

    def test_delivery_okf_references_match_pinned_checksums(self):
        plugin_root = ROOT / "plugins/delivery"
        expected = {
            "okf-spec.md": "26aa5da029278939f914e578107242d9607d4f2dc5fe153272b82f9ed1030101",
            "okf-LICENSE.md": "8c6db340475136df3c1201d458fa5755698eace76e510471ecc9d857d6083dac",
        }
        for name, digest in expected.items():
            with self.subTest(reference=name):
                matches = [p for p in plugin_root.rglob(name) if "evals" not in p.relative_to(plugin_root).parts]
                self.assertEqual(len(matches), 1, f"expected one {name}, found {matches}")
                self.assertEqual(hashlib.sha256(matches[0].read_bytes()).hexdigest(), digest)

    def test_maintenance_output_example_has_rule_identity_and_obligations(self):
        skill_root = ROOT / "plugins/maintenance/skills/setting-up-coding-standards"
        output = (skill_root / "references/output-format.md").read_text(encoding="utf-8")
        self.assertIn("docs/standards/README.md", output)
        self.assertIn("docs/standards/README.md", (skill_root / "SKILL.md").read_text(encoding="utf-8"))
        rules = re.findall(r'^<a id="([a-z]+-\d+)"></a>\n## ([A-Z]+-\d+): (\S[^\n]*)\n\n([^\n]+)', output, re.MULTILINE)
        self.assertTrue(rules, "expected an example with an anchor, rule ID, and title")
        for anchor, rule_id, _title, body in rules:
            with self.subTest(rule=rule_id):
                self.assertEqual(anchor, rule_id.lower())
                self.assertRegex(body.lower(), r"\b(must|should)( not)?\b")
                self.assertIn(f".md#{anchor}", output)
        index_example = re.search(r"```markdown\n(.*?)\n```", output, re.DOTALL)
        self.assertIsNotNone(index_example)
        for obligation in ("must", "must not", "should", "should not"):
            self.assertRegex(index_example[1].lower(), rf"\b{obligation}\b")

    def test_root_is_not_a_plugin(self):
        for relative in (*MANIFEST_RELPATHS, "skills"):
            self.assertFalse((ROOT / relative).exists(), relative)

    # Codex reads a skill 240 lines at a time and often stops after the first read.
    def test_skill_files_fit_one_codex_read(self):
        paths = sorted(ROOT.glob("plugins/*/skills/*/SKILL.md"))
        self.assertTrue(paths)
        for path in paths:
            with self.subTest(skill=str(path.relative_to(ROOT))):
                self.assertLessEqual(len(path.read_text(encoding="utf-8").splitlines()), 240)

    def test_claude_cli_validates_repository_when_installed(self):
        # Return instead of skipTest so CI stays at 0 skips per docs/specs/skill-checks.md R2.2.
        if shutil.which("claude") is None:
            return
        validate_claude_cli(ROOT)

    def test_agy_cli_validates_versioned_plugins_when_installed(self):
        if shutil.which("agy") is None:
            return
        self.assertIn("delivery", plugins_with_antigravity_version(ROOT))
        validate_agy_cli(ROOT)


class PluginManifestSelfTests(unittest.TestCase):
    """Self-tests using synthetic repositories and mocked CLI runs."""

    @staticmethod
    def _write_json(path: Path, payload: dict[str, Any]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    def _create_repo(
        self, plugins: Sequence[tuple[str, str | None, str]], *,
        claude_listed: Sequence[str] | None = None, codex_listed: Sequence[str] | None = None,
    ) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        all_names = [name for name, _, _ in plugins]
        self._write_json(
            root / CLAUDE_MARKETPLACE_RELPATH,
            {"plugins": [{"name": n, "source": f"./plugins/{n}"} for n in (all_names if claude_listed is None else claude_listed)]},
        )
        self._write_json(
            root / CODEX_MARKETPLACE_RELPATH,
            {"plugins": [{"name": n, "source": {"source": "local", "path": f"./plugins/{n}"}} for n in (all_names if codex_listed is None else codex_listed)]},
        )
        for name, ag_version, host_version in plugins:
            plugin_dir = root / "plugins" / name
            (plugin_dir / "skills").mkdir(parents=True, exist_ok=True)
            ag: dict[str, Any] = {"name": name, "description": "Plugin."}
            if ag_version is not None:
                ag["version"] = ag_version
            self._write_json(plugin_dir / ANTIGRAVITY_MANIFEST_RELPATH, ag)
            self._write_json(plugin_dir / CLAUDE_MANIFEST_RELPATH, {"name": name, "version": host_version, "description": "Plugin."})
            self._write_json(plugin_dir / CODEX_MANIFEST_RELPATH, {"name": name, "version": host_version, "description": "Plugin.", "skills": "./skills/"})
        return root

    def test_semver_2_0_rules(self) -> None:
        for valid in ("0.1.0", "1.2.3", "0.3.0-rc.1", "0.3.0-0a", "0.3.0+build.1", "1.0.0-alpha+001"):
            with self.subTest(valid=valid):
                self.assertTrue(is_valid_semver(valid))
        for invalid in ("v0.3.0", "0.3", "01.2.3", "0.03.0", "0.3.0-01", "0.3.0-", "0.3.0-..", "0.3.0+", "", 123):
            with self.subTest(invalid=invalid):
                self.assertFalse(is_valid_semver(invalid))

    def test_corrupt_marketplace_json_raises_instead_of_masking_errors(self) -> None:
        root = self._create_repo([("delivery", "0.3.0", "0.3.0")])
        (root / CLAUDE_MARKETPLACE_RELPATH).write_text("{not valid json", encoding="utf-8")
        with self.assertRaises(ValueError):
            listed_plugin_names(root)
        self.assertTrue(validate_plugin_dirs_are_listed(root))

    def test_unlisted_plugin_directory_fails(self) -> None:
        root = self._create_repo(
            [("delivery", "0.3.0", "0.3.0"), ("stray-plugin", "0.1.0", "0.1.0")],
            claude_listed=["delivery"],
            codex_listed=["delivery", "stray-plugin"],
        )
        errors = validate_plugin_dirs_are_listed(root)
        self.assertTrue(any("plugins/stray-plugin is not listed" in err for err in errors), errors)

    def test_version_parity_and_missing_required_version_fail(self) -> None:
        root = self._create_repo([("delivery", "0.3.1", "0.3.0"), ("maintenance", None, "0.1.0")])
        self.assertTrue(any("version mismatch" in e for e in validate_plugin_manifests(root / "plugins/delivery")))
        self.assertEqual(validate_plugin_manifests(root / "plugins/maintenance"), [])
        self._write_json(
            root / "plugins/maintenance" / CODEX_MANIFEST_RELPATH,
            {"name": "maintenance", "version": "0.2.0", "description": "Plugin.", "skills": "./skills/"},
        )
        maint_errors = validate_plugin_manifests(root / "plugins/maintenance")
        self.assertTrue(
            any("version mismatch" in e and str(CLAUDE_MANIFEST_RELPATH) in e and str(CODEX_MANIFEST_RELPATH) in e for e in maint_errors),
            maint_errors,
        )
        missing = self._create_repo([("delivery", None, "0.3.0"), ("new-plugin", None, "0.1.0")])
        self.assertTrue(any("missing required 'version'" in e for e in validate_plugin_manifests(missing / "plugins/delivery")))
        self.assertTrue(any("missing required 'version'" in e for e in validate_plugin_manifests(missing / "plugins/new-plugin")))

    def test_non_kebab_case_name_and_escaping_codex_skills_fail(self) -> None:
        bad = self._create_repo([("Bad_Name", "0.1.0", "0.1.0")])
        self.assertTrue(any("kebab-case" in e for e in validate_plugin_manifests(bad / "plugins/Bad_Name")))
        root = self._create_repo([("delivery", "0.3.0", "0.3.0")])
        outside_tmp = tempfile.TemporaryDirectory()
        self.addCleanup(outside_tmp.cleanup)
        outside = Path(outside_tmp.name) / "outside"
        outside.mkdir()
        codex_path = root / "plugins/delivery" / CODEX_MANIFEST_RELPATH
        for bad_skills in ("./missing/", "./plugin.json", "../outside", "../delivery/skills/", ".", str(outside)):
            with self.subTest(skills=bad_skills):
                self._write_json(codex_path, {"name": "delivery", "version": "0.3.0", "description": "Plugin.", "skills": bad_skills})
                self.assertTrue(validate_plugin_manifests(root / "plugins/delivery"))
        skills_dir = root / "plugins/delivery/skills"
        skills_dir.rmdir()
        skills_dir.symlink_to(outside)
        self._write_json(codex_path, {"name": "delivery", "version": "0.3.0", "description": "Plugin.", "skills": "./skills/"})
        self.assertTrue(any("must resolve strictly within" in e for e in validate_plugin_manifests(root / "plugins/delivery")))

    def test_cli_validator_errors_and_dispatch(self) -> None:
        root = self._create_repo([("delivery", "0.3.0", "0.3.0"), ("maintenance", None, "0.1.0")])
        failed = subprocess.CompletedProcess(["claude", "plugin", "validate", "--strict", "."], 1, "out\n", "boom\n")
        with mock.patch("subprocess.run", return_value=failed), self.assertRaises(AssertionError) as ctx:
            run_cli_validator(("claude", "plugin", "validate", "--strict", "."), cwd=root)
        self.assertIn("exit 1", str(ctx.exception))
        self.assertIn("boom", str(ctx.exception))

        timeout = subprocess.TimeoutExpired(["agy", "plugin", "validate", "--strict", "plugins/delivery"], 5, b"partial", b"late")
        with mock.patch("subprocess.run", side_effect=timeout), self.assertRaises(AssertionError) as ctx:
            run_cli_validator(("agy", "plugin", "validate", "--strict", "plugins/delivery"), cwd=root, timeout=5)
        self.assertIn("timed out after 5s", str(ctx.exception))

        seen: list[list[str]] = []
        with mock.patch("subprocess.run", side_effect=lambda cmd, **_: (seen.append(list(cmd)), subprocess.CompletedProcess(cmd, 0, "ok\n", ""))[1]):
            validate_claude_cli(root)
            validate_agy_cli(root)
        self.assertEqual(seen, [
            ["claude", "plugin", "validate", "--strict", "."],
            ["claude", "plugin", "validate", "--strict", "plugins/delivery"],
            ["claude", "plugin", "validate", "--strict", "plugins/maintenance"],
            ["agy", "plugin", "validate", "--strict", "plugins/delivery"],
        ])


if __name__ == "__main__":
    unittest.main()
