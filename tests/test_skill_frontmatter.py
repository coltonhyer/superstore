"""Contract tests for SKILL.md YAML frontmatter using the PyYAML-backed parser."""

from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from tests._skill_checks import (
    ROOT,
    FrontmatterError,
    discover_skill_files,
    parse_skill_file,
    parse_skill_frontmatter,
)


class RepositorySkillFrontmatterTests(unittest.TestCase):
    """Validate every SKILL.md file published in this repository."""

    def test_all_repository_skills_have_valid_frontmatter(self):
        skill_paths = discover_skill_files(ROOT)
        self.assertTrue(skill_paths, "expected at least one plugin SKILL.md")
        for path in skill_paths:
            with self.subTest(skill=str(path.relative_to(ROOT))):
                data = parse_skill_file(path)
                self.assertEqual(data["name"], path.parent.name)


class SkillFrontmatterParserTests(unittest.TestCase):
    """Positive and negative tests for strict SKILL.md validation."""

    def _write_skill(self, folder_name: str, content: str | bytes) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        skill_dir = Path(tmp.name) / folder_name
        skill_dir.mkdir()
        path = skill_dir / "SKILL.md"
        path.write_bytes(content) if isinstance(content, bytes) else path.write_text(content, encoding="utf-8")
        return path

    def assertInvalid(self, text: str, *, expected_name: str = "demo-skill", fragment: str = "") -> None:
        with self.assertRaises(FrontmatterError) as ctx:
            parse_skill_frontmatter(text, expected_name=expected_name)
        if fragment:
            self.assertIn(fragment, str(ctx.exception))

    def test_valid_scalars_and_blocks(self):
        plain = self._write_skill(
            "demo-skill-1",
            "---\nname: demo-skill-1\ndescription: Validate single-line scalars. # comment\n---\n\n# Demo\n",
        )
        self.assertEqual(
            parse_skill_file(plain),
            {"name": "demo-skill-1", "description": "Validate single-line scalars."},
        )
        for doc, expected in (
            ('name: "demo-skill"\ndescription: "Colon: val, \\"q\\", nl\\n"', 'Colon: val, "q", nl\n'),
            ("name: 'demo-skill'\ndescription: 'It''s safe: ''q'''", "It's safe: 'q'"),
            ('name: demo-skill\ndescription: "First: ok\n  second\n\n  para two"', "First: ok second\npara two"),
        ):
            with self.subTest(expected=expected):
                self.assertEqual(parse_skill_frontmatter(f"---\n{doc}\n---\n\n# Body\n", expected_name="demo-skill")["description"], expected)

        for indicator, expected in (
            (">", "Line one: a line two\nPara two\n"),
            (">-", "Line one: a line two\nPara two"),
            ("|", "Line one: a\nline two\n\nPara two\n"),
            ("|-", "Line one: a\nline two\n\nPara two"),
        ):
            with self.subTest(indicator=indicator):
                doc = f"---\nname: demo-skill\ndescription: {indicator}\n  Line one: a\n  line two\n\n  Para two\nlicense: MIT\n---\n\n# Body\n"
                data = parse_skill_frontmatter(doc, expected_name="demo-skill")
                self.assertEqual((data["description"], data["license"]), (expected, "MIT"))

    def test_valid_optional_fields_and_angle_brackets(self):
        block = (
            "---\nname: demo-skill\ndescription: Use when < 10ms, score > 90, x<=5, spec -> code, <100ms.\n"
            "license: Apache-2.0\ncompatibility: Claude Code and Codex\n"
            'metadata:\n  author: superstore\n  version: "1.2"\n  stable: true\n'
            "allowed-tools:\n  - Read\n  - Bash(git:*)\n---\n\n# Body\n"
        )
        data = parse_skill_frontmatter(block, expected_name="demo-skill")
        self.assertIn("x<=5", data["description"])
        self.assertEqual(data["metadata"], {"author": "superstore", "version": "1.2", "stable": True})
        self.assertEqual(data["allowed-tools"], ["Read", "Bash(git:*)"])

        flow = parse_skill_frontmatter(
            '---\nname: demo-skill\ndescription: Flow.\nmetadata: {author: "team", rev: 3}\nallowed-tools: [Read, "Grep"]\n---\n\n# Body\n',
            expected_name="demo-skill",
        )
        self.assertEqual((flow["metadata"], flow["allowed-tools"]), ({"author": "team", "rev": 3}, ["Read", "Grep"]))
        str_tools = parse_skill_frontmatter(
            "---\nname: demo-skill\ndescription: Str.\nallowed-tools: Bash(git:*) Read\n---\n\n# Body\n",
            expected_name="demo-skill",
        )
        self.assertEqual(str_tools["allowed-tools"], "Bash(git:*) Read")

    def test_rejects_bad_fences_bom_and_empty_body(self):
        for text, fragment in (
            ("name: demo-skill\ndescription: No fence.\n---\n\n# Body\n", "line 1"),
            ("\n---\nname: demo-skill\ndescription: Blank.\n---\n\n# Body\n", "leading blank"),
            ("---\nname: demo-skill\ndescription: Unclosed.\n\n# Body\n", "closing '---'"),
            ("---\nname: demo-skill\ndescription: Dot closer.\n...\n\n# Body\n", "closing '---'"),
            ("---\nname: demo-skill\ndescription: Dot closer.\n...\n\n# Heading\n\n---\n\nBody.\n", "closing '---'"),
            ("---\nname: demo-skill\ndescription: Ok.\n---\n   \n", "body"),
        ):
            with self.subTest(fragment=fragment):
                self.assertInvalid(text, fragment=fragment)

        with self.assertRaisesRegex(FrontmatterError, "BOM"):
            parse_skill_file(self._write_skill("demo-skill", b"\xef\xbb\xbf---\nname: demo-skill\ndescription: BOM.\n---\n\n# Body\n"))

    def test_rejects_yaml_syntax_and_structure_errors(self):
        for fm in (
            "name: demo-skill\ndescription: foo: bar",
            "name: demo-skill\ndescription: trailing:",
            'name: demo-skill\ndescription: "unclosed double quote',
            "name: demo-skill\ndescription: 'unclosed single quote",
            "name: demo-skill\ndescription: [unclosed",
            "name: demo-skill\ndescription: {unclosed",
            "name: demo-skill\ndescription: ok\nallowed-tools: [Read, Write",
            "name: demo-skill\ndescription: ok\nmetadata: {author: team",
            "\tname: demo-skill\ndescription: Ok.",
            "name: demo-skill\ndescription: Ok.\nmetadata:\n\tauthor: a",
            "name: demo-skill\ndescription: Ok.\nallowed-tools:\n\t- Read",
            "name: demo-skill\ndescription: Ok.\n[a, b]: c",
            "",
            "- item",
        ):
            with self.subTest(fm=fm):
                self.assertInvalid(f"---\n{fm}\n---\n\n# Body\n")
        for dup in (
            "name: demo-skill\ndescription: One.\ndescription: Two.",
            'name: demo-skill\n"name": demo-skill\ndescription: Ok.',
            "name: demo-skill\ndescription: Ok.\nmetadata:\n  author: a\n  author: b",
        ):
            with self.subTest(dup=dup):
                self.assertInvalid(f"---\n{dup}\n---\n\n# Body\n", fragment="duplicate")
        for merge_fm in (
            "<<: {name: demo-skill, description: Ok.}",
            "<<: {name: wrong, description: first}\n<<: {name: demo-skill, description: second}",
        ):
            with self.subTest(merge_fm=merge_fm):
                self.assertInvalid(f"---\n{merge_fm}\n---\n\n# Body\n", fragment="merge")

    def test_rejects_contract_violations(self):
        for doc, fragment in (
            ("name: demo-skill", "Missing required"),
            ("description: Only desc.", "Missing required"),
            ("name: demo-skill\ndescription: Ok.\ntools: extra", "Unknown"),
            ("name: demo-skill\ndescription: Ok.\n123: bad", "keys must be strings"),
            ("name: demo-skill\ndescription: Ok.\non: bad", "keys must be strings"),
            (f"name: {'a' * 65}\ndescription: Ok.", "64"),
            ('name: demo-skill\ndescription: ""', "non-empty"),
            ('name: demo-skill\ndescription: "   "', "non-empty"),
            (f"name: demo-skill\ndescription: {'x' * 1025}", "1024"),
            ("name: demo-skill\ndescription: Has <b>bold</b>.", "HTML/XML"),
            ("name: demo-skill\ndescription: Bad </description><instructions>x</instructions>.", "HTML/XML"),
            ("name: demo-skill\ndescription: Has <!-- comment -->.", "HTML/XML"),
            ("name: demo-skill\ndescription: Ok.\nlicense: 123", "'license'"),
            ("name: demo-skill\ndescription: Ok.\ncompatibility: true", "'compatibility'"),
            ("name: demo-skill\ndescription: Ok.\nmetadata: [a, b]", "YAML mapping"),
            ("name: demo-skill\ndescription: Ok.\nmetadata: {a: [1]}", "scalar"),
            ("name: demo-skill\ndescription: Ok.\nmetadata: {a: {b: 1}}", "scalar"),
            ("name: demo-skill\ndescription: Ok.\nmetadata: {a: null}", "scalar"),
            ("name: demo-skill\ndescription: Ok.\nmetadata:\n  tags: !!set {a, b}", "scalar"),
            ("name: demo-skill\ndescription: Ok.\nmetadata:\n  blob: !!binary R0lGODlh", "scalar"),
            ('name: demo-skill\ndescription: Ok.\nallowed-tools: "   "', "allowed-tools"),
            ("name: demo-skill\ndescription: Ok.\nallowed-tools: [Read, 1]", "allowed-tools"),
            ("name: demo-skill\ndescription: Ok.\nallowed-tools: 42", "allowed-tools"),
        ):
            name = "a" * 65 if "64" == fragment else "demo-skill"
            with self.subTest(doc=doc):
                self.assertInvalid(f"---\n{doc}\n---\n\n# Body\n", expected_name=name, fragment=fragment)

        self.assertEqual(
            parse_skill_frontmatter(f"---\nname: {'a' * 64}\ndescription: Ok.\n---\n\n# Body\n", expected_name="a" * 64)["name"],
            "a" * 64,
        )
        for bad_name in ("Demo-Skill", "demo_skill", "-demo", "demo-", "demo--skill"):
            with self.subTest(bad_name=bad_name):
                self.assertInvalid(f"---\nname: {bad_name}\ndescription: Ok.\n---\n\n# Body\n", expected_name=bad_name, fragment="kebab-case")
        with self.assertRaisesRegex(FrontmatterError, "match skill directory name"):
            parse_skill_file(self._write_skill("expected-folder", "---\nname: other-name\ndescription: Ok.\n---\n\n# Body\n"))


if __name__ == "__main__":
    unittest.main()
