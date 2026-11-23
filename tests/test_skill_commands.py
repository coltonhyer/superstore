import functools
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]

OPEN_FENCE = re.compile(r"^(?P<indent>[ \t]*)```(?:sh|bash|shell)[ \t]*$")
CLOSE_FENCE = re.compile(r"^[ \t]*```[ \t]*$")


def shell_blocks(root: Path = ROOT):
    """Return {(file, first line): text} for every fenced shell block."""
    patterns = (
        "plugins/*/skills/*/SKILL.md",
        "plugins/*/skills/*/references/*.md",
        "plugins/*/references/*.md",
    )
    paths = sorted(
        path
        for pattern in patterns
        for path in root.glob(pattern)
        if path.name not in {"okf-spec.md", "okf-LICENSE.md"}
    )
    blocks = {}
    for path in paths:
        name = path.relative_to(root).as_posix()
        lines = path.read_text(encoding="utf-8").split("\n")
        i = 0
        while i < len(lines):
            opening = OPEN_FENCE.match(lines[i])
            i += 1
            if not opening:
                continue
            indent = opening["indent"]
            body = []
            while i < len(lines) and not CLOSE_FENCE.match(lines[i]):
                line = lines[i]
                body.append(
                    line[len(indent):] if line.startswith(indent) else line.lstrip()
                )
                i += 1
            i += 1
            key = (name, body[0])
            if key in blocks:
                raise AssertionError(f"two shell blocks share the key {key!r}")
            blocks[key] = "\n".join(body) + "\n"
    return blocks


def block(name, first_line):
    try:
        return shell_blocks()[(name, first_line)]
    except KeyError:
        raise AssertionError(
            f"{name} has no shell block that starts with {first_line!r}"
        ) from None


COVERED = []


def covers(name, first_line):
    """Register a test for one block and hand it the block's current text."""

    def decorate(test):
        COVERED.append((name, first_line))

        @functools.wraps(test)
        def run(self):
            return test(self, block(name, first_line))

        return run

    return decorate


def scratch_env(home, path):
    return {
        "PATH": path,
        "HOME": str(home),
        "LC_ALL": "C",
        "TZ": "UTC",
        "JJ_CONFIG": "/dev/null",
        "JJ_EDITOR": "false",
        "GIT_EDITOR": "false",
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_CONFIG_NOSYSTEM": "1",
    }


def sh(command, cwd, env):
    done = subprocess.run(
        ["sh", "-c", command],
        cwd=cwd,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        timeout=30,
    )
    return done.returncode, done.stdout.decode(), done.stderr.decode()


def exact_lines(output):
    """Split on newlines only, so a stray carriage return stays visible."""
    if output == "":
        return []
    assert output.endswith("\n"), f"output does not end in a newline: {output!r}"
    return output[:-1].split("\n")


class SkillCommandTests(unittest.TestCase):
    def test_every_block_has_a_test_and_every_test_a_block(self):
        keys = set(shell_blocks())
        self.assertEqual(sorted(keys - set(COVERED)), [], "blocks with no test")
        self.assertEqual(sorted(set(COVERED) - keys), [], "tests with no block")
        self.assertEqual(len(COVERED), len(set(COVERED)))

    DOCUMENTS = "plugins/delivery/references/documents.md"
    APPROVED = ["docs/specs/billing.md", "docs/specs/invoices.md"]

    def scratch_repo(self, setup):
        """Commit a retired spec and user files, then leave mixed edits behind."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home, repo = Path(tmp.name, "home"), Path(tmp.name, "repo")
        home.mkdir()
        (repo / "docs/specs").mkdir(parents=True)
        env = scratch_env(home, os.environ["PATH"])
        for tool in ("GIT_AUTHOR", "GIT_COMMITTER"):
            env |= {f"{tool}_NAME": "Test", f"{tool}_EMAIL": "test@example.com"}
        env |= {"JJ_USER": "Test", "JJ_EMAIL": "test@example.com"}

        def run(command):
            code, out, err = sh(command, repo, env)
            self.assertEqual(code, 0, f"{command}\n{err}")
            return out

        for name in ("docs/specs/invoices.md", "staged.txt", "edited.txt"):
            (repo / name).write_text("before\n", encoding="utf-8")
        run(setup)
        for name in (*self.APPROVED, "staged.txt", "edited.txt"):
            (repo / name).write_text("after the edit\n", encoding="utf-8")
        return run

    @unittest.skipUnless(shutil.which("git"), "Git is required")
    @covers(DOCUMENTS, "git add -- docs/specs/billing.md docs/specs/invoices.md")
    def test_git_approval_commit_leaves_user_edits_alone(self, text):
        run = self.scratch_repo("git init -q && git add . && git commit -qm base")
        run("git add staged.txt")
        run(text)
        self.assertEqual(
            exact_lines(run("git show --format= --name-only HEAD")), self.APPROVED
        )
        self.assertEqual(
            exact_lines(run("git status --porcelain")),
            [" M edited.txt", "M  staged.txt"],
        )

    @unittest.skipUnless(
        shutil.which("jj") and shutil.which("git"),
        "Jujutsu and Git are required",
    )
    @covers(
        DOCUMENTS,
        'jj split -m "docs: approve billing spec" '
        "docs/specs/billing.md docs/specs/invoices.md",
    )
    def test_jj_approval_commit_leaves_user_edits_alone(self, text):
        run = self.scratch_repo("jj git init && jj commit -m base")
        run('jj describe -m "user work"')
        run(text)
        self.assertEqual(
            exact_lines(run("jj diff -r @- --name-only")), self.APPROVED
        )
        self.assertEqual(
            exact_lines(run("jj diff --name-only")), ["edited.txt", "staged.txt"]
        )
        self.assertEqual(
            exact_lines(run("jj log --no-graph -r '@-|@' -T description")),
            ["user work", "docs: approve billing spec"],
        )

    def test_shell_blocks_discovers_plugin_references(self):
        with tempfile.TemporaryDirectory() as tmp:
            temp_root = Path(tmp)
            ref = temp_root / "plugins/demo/references/shared.md"
            ref.parent.mkdir(parents=True)
            ref.write_text(
                "# Shared\n\n```sh\necho hello\npwd\n```\n",
                encoding="utf-8",
            )
            self.assertEqual(
                shell_blocks(root=temp_root),
                {
                    ("plugins/demo/references/shared.md", "echo hello"): (
                        "echo hello\npwd\n"
                    )
                },
            )


if __name__ == "__main__":
    unittest.main()
