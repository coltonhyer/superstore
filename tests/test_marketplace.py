import hashlib
import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
CODEX_INDEX = ROOT / ".agents/plugins/marketplace.json"
CLAUDE_INDEX = ROOT / ".claude-plugin/marketplace.json"
MANIFESTS = (
    ".codex-plugin/plugin.json",
    ".claude-plugin/plugin.json",
    "plugin.json",
)


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


class MarketplaceLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.codex_plugins = load_json(CODEX_INDEX)["plugins"]
        cls.claude_plugins = load_json(CLAUDE_INDEX)["plugins"]
        cls.codex = {
            plugin["name"]: plugin for plugin in cls.codex_plugins
        }
        cls.claude = {
            plugin["name"]: plugin for plugin in cls.claude_plugins
        }

    def test_marketplace_plugin_names_are_unique(self):
        for index, plugins in (
            ("Codex", self.codex_plugins),
            ("Claude", self.claude_plugins),
        ):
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

    def test_listed_plugins_are_self_contained(self):
        root_readme = (ROOT / "README.md").read_text(encoding="utf-8")

        for name in self.codex:
            plugin_root = ROOT / "plugins" / name
            with self.subTest(plugin=name):
                self.assertTrue((plugin_root / "README.md").is_file())
                self.assertTrue((plugin_root / "skills").is_dir())
                self.assertIn(f"(plugins/{name}/README.md)", root_readme)

                descriptions = []
                for relative in MANIFESTS:
                    manifest = plugin_root / relative
                    self.assertTrue(manifest.is_file(), str(manifest))
                    data = load_json(manifest)
                    self.assertEqual(data["name"], name)
                    description = data.get("description")
                    self.assertIsInstance(description, str)
                    self.assertTrue(description.strip())
                    descriptions.append(description)
                self.assertEqual(len(set(descriptions)), 1)

    def test_plugin_json_files_parse(self):
        roots = (
            ROOT / ".agents/plugins",
            ROOT / ".claude-plugin",
            ROOT / "plugins",
        )
        for root in roots:
            for path in root.rglob("*.json"):
                with self.subTest(path=path.relative_to(ROOT)):
                    load_json(path)

    def test_public_skill_names_are_disjoint_across_plugins(self):
        seen = {}
        for name in self.codex:
            skills_root = ROOT / "plugins" / name / "skills"
            for path in skills_root.iterdir():
                if not path.is_dir():
                    continue
                with self.subTest(plugin=name, skill=path.name):
                    self.assertNotIn(
                        path.name,
                        seen,
                        f"skill {path.name!r} shared by {seen.get(path.name)} and {name}",
                    )
                    seen[path.name] = name

    def test_delivery_skills_and_links_are_valid(self):
        plugin_root = ROOT / "plugins/delivery"
        skills = {
            path.name
            for path in (plugin_root / "skills").iterdir()
            if path.is_dir()
        }
        self.assertTrue(skills, "delivery must publish at least one skill")
        expected_skill_files = {
            plugin_root / "skills" / skill / "SKILL.md"
            for skill in skills
        }
        self.assertEqual(
            {
                path
                for path in (plugin_root / "skills").rglob("SKILL.md")
                if "evals" not in path.relative_to(plugin_root / "skills").parts
            },
            expected_skill_files,
        )
        codex = load_json(plugin_root / ".codex-plugin/plugin.json")
        self.assertEqual(codex["skills"], "./skills/")
        self.assertLessEqual(len(codex["interface"]["defaultPrompt"]), 3)
        readme = plugin_root / "README.md"
        readme_text = readme.read_text(encoding="utf-8")
        for skill in sorted(skills):
            with self.subTest(skill=skill):
                self.assertIn(f"(skills/{skill}/SKILL.md)", readme_text)

        skill_references = sorted(
            path
            for skill_dir in (plugin_root / "skills").iterdir()
            if skill_dir.is_dir() and (skill_dir / "references").is_dir()
            for path in (skill_dir / "references").rglob("*.md")
            if path.name not in {"okf-spec.md", "okf-LICENSE.md"}
        )
        plugin_references_dir = plugin_root / "references"
        plugin_references = (
            sorted(
                path
                for path in plugin_references_dir.rglob("*.md")
                if path.name not in {"okf-spec.md", "okf-LICENSE.md"}
            )
            if plugin_references_dir.is_dir()
            else []
        )
        contained_documents = [
            *sorted(expected_skill_files),
            *skill_references,
            *plugin_references,
        ]
        plugin_root_resolved = plugin_root.resolve()
        fence_pattern = re.compile(
            r"(?ms)^[ \t]*(`{3,}|~{3,})[^\n]*\n.*?^[ \t]*\1[ \t]*$"
        )
        link_pattern = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
        for document in (readme, *contained_documents):
            prose = fence_pattern.sub("", document.read_text(encoding="utf-8"))
            for target in link_pattern.findall(prose):
                if "://" not in target and not target.startswith("#"):
                    path_part = target.split("#", 1)[0]
                    target_path = document.parent / path_part
                    with self.subTest(document=document.relative_to(ROOT), target=target):
                        self.assertTrue(target_path.is_file())
                        if document != readme:
                            self.assertTrue(
                                target_path.resolve().is_relative_to(plugin_root_resolved),
                                f"{document.relative_to(ROOT)} -> {target}",
                            )

    def test_listed_plugins_have_matching_manifest_versions(self):
        for name in self.codex:
            plugin_root = ROOT / "plugins" / name
            with self.subTest(plugin=name):
                claude_version = load_json(
                    plugin_root / ".claude-plugin/plugin.json"
                ).get("version")
                codex_version = load_json(
                    plugin_root / ".codex-plugin/plugin.json"
                ).get("version")
                self.assertIsInstance(claude_version, str)
                self.assertIsInstance(codex_version, str)
                self.assertTrue(claude_version.strip())
                self.assertEqual(claude_version, codex_version)

    def test_maintenance_has_two_public_skills_and_valid_links(self):
        plugin_root = ROOT / "plugins/maintenance"
        skill = plugin_root / "skills/setting-up-coding-standards/SKILL.md"
        review = plugin_root / "skills/reviewing-coding-standards/SKILL.md"
        self.assertEqual(set((plugin_root / "skills").rglob("SKILL.md")), {skill, review})
        self.assertEqual(
            load_json(plugin_root / ".codex-plugin/plugin.json")["skills"],
            "./skills/",
        )
        readme = plugin_root / "README.md"
        self.assertIn(
            "(skills/setting-up-coding-standards/SKILL.md)",
            readme.read_text(encoding="utf-8"),
        )
        self.assertIn(
            "(skills/reviewing-coding-standards/SKILL.md)",
            readme.read_text(encoding="utf-8"),
        )
        skill_text = skill.read_text(encoding="utf-8")
        for reference in ("output-format.md", "research.md"):
            self.assertIn(f"(references/{reference})", skill_text)

        for document in (readme, skill, review, skill.parent / "references/research.md"):
            for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", document.read_text(encoding="utf-8")):
                if "://" not in target and not target.startswith("#"):
                    with self.subTest(document=document.relative_to(ROOT), target=target):
                        self.assertTrue((document.parent / target.split("#")[0]).is_file())

    def test_delivery_okf_references_match_pinned_checksums(self):
        plugin_root = ROOT / "plugins/delivery"
        expected = {
            "okf-spec.md": "26aa5da029278939f914e578107242d9607d4f2dc5fe153272b82f9ed1030101",
            "okf-LICENSE.md": "8c6db340475136df3c1201d458fa5755698eace76e510471ecc9d857d6083dac",
        }
        for name, digest in expected.items():
            with self.subTest(reference=name):
                matches = [
                    path
                    for path in plugin_root.rglob(name)
                    if "evals" not in path.relative_to(plugin_root).parts
                ]
                self.assertEqual(len(matches), 1, f"expected one {name}, found {matches}")
                self.assertEqual(hashlib.sha256(matches[0].read_bytes()).hexdigest(), digest)

    def test_maintenance_output_example_has_rule_identity_and_obligations(self):
        skill_root = ROOT / "plugins/maintenance/skills/setting-up-coding-standards"
        output = (skill_root / "references/output-format.md").read_text(encoding="utf-8")
        self.assertIn("docs/standards/README.md", output)
        self.assertIn(
            "docs/standards/README.md",
            (skill_root / "SKILL.md").read_text(encoding="utf-8"),
        )
        rules = re.findall(
            r'^<a id="([a-z]+-\d+)"></a>\n## ([A-Z]+-\d+): (\S[^\n]*)\n\n([^\n]+)',
            output,
            re.MULTILINE,
        )
        self.assertTrue(rules, "expected an example with an anchor, rule ID, and title")
        for anchor, rule_id, title, body in rules:
            with self.subTest(rule=rule_id):
                self.assertEqual(anchor, rule_id.lower())
                self.assertRegex(body.lower(), r"\b(must|should)( not)?\b")
                self.assertIn(f".md#{anchor}", output)

        index_example = re.search(r"```markdown\n(.*?)\n```", output, re.DOTALL)
        self.assertIsNotNone(index_example)
        for obligation in ("must", "must not", "should", "should not"):
            self.assertRegex(index_example[1].lower(), rf"\b{obligation}\b")

    def test_root_is_not_a_plugin(self):
        for relative in (*MANIFESTS, "skills"):
            self.assertFalse((ROOT / relative).exists(), relative)

    # Codex reads a skill 240 lines at a time and often stops after the first read.
    def test_skill_files_fit_one_codex_read(self):
        paths = sorted(ROOT.glob("plugins/*/skills/*/SKILL.md"))
        self.assertTrue(paths)
        for path in paths:
            with self.subTest(skill=str(path.relative_to(ROOT))):
                lines = len(path.read_text(encoding="utf-8").splitlines())
                self.assertLessEqual(lines, 240)


if __name__ == "__main__":
    unittest.main()
