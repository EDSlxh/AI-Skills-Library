"""Regression tests for the synchronization and validator preflight."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import sync_github as sync


class SyncTests(unittest.TestCase):
    def test_private_paths_at_any_depth(self):
        for name in ("Backups/a", "skills/x/backups/a", ".ENV", "skills\\x\\.LOCAL\\a",
                     "nested/Plugins/a", "keys/a.KEY", "nested/a.PEM"):
            with self.subTest(name=name), self.assertRaisesRegex(SystemExit, "Private paths"):
                sync.reject_private_paths([name])
        sync.reject_private_paths([".env.example", "skills/x/.env.example", ".gitignore",
                                   ".github/workflows/check.yml", "skills/x/backups-guide.md"])

    def test_deleted_secret_remains_in_history(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(sync, "ROOT", Path(folder)):
            sync.run(["git", "init", "--quiet"])
            git = ["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                   "-c", "core.hooksPath=" + str(Path(folder) / "unused")]
            sync.run([*git, "commit", "--quiet", "--allow-empty", "-m", "Baseline"])
            sync.run(["git", "update-ref", "refs/remotes/origin/main", "HEAD"])
            path = Path(folder) / "skills/x/Backups/private.PEM"
            path.parent.mkdir(parents=True)
            path.write_text("synthetic fixture", encoding="utf-8")
            sync.run(["git", "add", "--", path.relative_to(folder).as_posix()])
            sync.run([*git, "commit", "--quiet", "-m", "Add fixture"])
            path.unlink()
            sync.reject_non_deleted_candidates([path.relative_to(folder).as_posix()])
            sync.run(["git", "add", "--", path.relative_to(folder).as_posix()])
            sync.run([*git, "commit", "--quiet", "-m", "Delete fixture"])
            self.assertFalse(path.exists())
            with self.assertRaisesRegex(SystemExit, "skills/x/Backups/private.PEM"):
                sync.reject_private_history("origin/main..HEAD")

    def test_missing_validator_dependency_leaves_lock_bytes_intact(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "tools").mkdir()
            (root / "catalog").mkdir()
            target = root / "tools/validate_library.py"
            shutil.copyfile(Path(sync.__file__).with_name(target.name), target)
            (root / "skills.json").write_text(json.dumps({"skills": []}), encoding="utf-8")
            lock = root / "catalog/content-lock.json"
            original = b'{"skills":{}}\r\n'
            lock.write_bytes(original)
            # Disable site loading so this also exercises the failure on the pinned interpreter.
            result = subprocess.run([sys.executable, "-I", "-S", str(target), "--write-lock"],
                                    capture_output=True, text=True, timeout=15)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("pinned validator Python", result.stderr)
            self.assertEqual(lock.read_bytes(), original)

    def test_pinned_interpreter_precedes_default(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.assertEqual(sync.validator_python(root), sys.executable)
            (root / ".local").mkdir()
            (root / ".local/runtime.json").write_text('{"python":"env/python.exe"}', encoding="utf-8")
            self.assertEqual(sync.validator_python(root), str(root / "env/python.exe"))



class HookTests(unittest.TestCase):
    def test_push_validates_actual_tip_and_history(self):
        source = Path(sync.__file__).resolve().parents[1]
        git_vars = sync.run(["git", "rev-parse", "--local-env-vars"], capture=True).splitlines() if (source / ".git").exists() else []
        env = {key: value for key, value in os.environ.items() if key not in git_vars}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for entry in source.iterdir():
                if entry.name in {".git", ".local", "backups", "plugins", "__pycache__"} or entry.is_symlink():
                    continue
                if entry.is_dir():
                    shutil.copytree(entry, root / entry.name, ignore=shutil.ignore_patterns("__pycache__"))
                elif entry.is_file():
                    shutil.copyfile(entry, root / entry.name)
            runtime = root / ".local/runtime.json"
            runtime.parent.mkdir()
            runtime.write_text(json.dumps({"python": sys.executable}), encoding="utf-8")
            (runtime.parent / "agent-links.json").write_text('{"links":[]}', encoding="utf-8")
            env["USERPROFILE"] = str(runtime.parent)
            env["HOME"] = str(runtime.parent)

            def git(*args, **kwargs):
                return subprocess.run(["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                                       "-c", "core.hooksPath=unused", *args], cwd=root, env=env,
                                      encoding="utf-8", capture_output=True, timeout=60, **kwargs)

            def commit(message, *files):
                git("add", "--", *files, check=True)
                git("commit", "--quiet", "-m", message, check=True)
                return git("rev-parse", "HEAD", check=True).stdout.strip()

            git("init", "--quiet", check=True)
            base = commit("baseline", *sorted(entry.name for entry in root.iterdir() if entry.name not in {".git", ".local"}))
            notes = root / "notes.txt"
            notes.write_text("public fixture", encoding="utf-8")
            clean = commit("clean", "notes.txt")
            lock = root / "catalog/content-lock.json"
            valid_lock = lock.read_bytes()
            lock.write_text('{"skills": {}}', encoding="utf-8")
            bad_lock = commit("broken lock", "catalog/content-lock.json")
            lock.write_bytes(valid_lock)
            repaired_lock = commit("repair historical lock", "catalog/content-lock.json")
            git("checkout", "--quiet", "--detach", clean, check=True)
            skill = root / "skills/start-workflow/SKILL.md"
            original = skill.read_bytes()
            skill.write_bytes(original + b"\nTemporary change with a stale lock.\n")
            commit("stale skill hashes", "skills/start-workflow/SKILL.md")
            skill.write_bytes(original)
            repaired_skill = commit("restore skill matching lock", "skills/start-workflow/SKILL.md")
            git("checkout", "--quiet", "--detach", clean, check=True)
            notes.write_text("ghp_" + "a" * 30, encoding="utf-8")
            commit("historical fixture", "notes.txt")
            notes.unlink()
            bad_history = commit("remove historical fixture", "notes.txt")
            git("checkout", "--quiet", "--detach", clean, check=True)

            for oid, accepted, evidence in ((clean, True, ""), (bad_lock, False, "stale content-lock"),
                                             (repaired_lock, False, "stale content-lock"),
                                             (repaired_skill, False, "stale content-lock"),
                                             (bad_history, False, "notes.txt:1:")):
                with self.subTest(oid=oid):
                    result = git("-c", "alias.run-hook=!sh .githooks/pre-push", "run-hook",
                                 input=f"refs/heads/topic {oid} refs/heads/topic {base}\n")
                    self.assertEqual(result.returncode, 0 if accepted else 1, result.stdout + result.stderr)
                    self.assertIn(evidence, result.stdout + result.stderr)

    def test_staged_path_and_content_checks(self):
        source = Path(sync.__file__).resolve().parents[1]
        git_vars = sync.run(["git", "rev-parse", "--local-env-vars"], capture=True).splitlines()
        environment = {key: value for key, value in os.environ.items() if key not in git_vars}
        for name, staged, expected in (
            ("notes.txt", b"\0" + ("ghp_" + "a" * 30).encode(), 1),
            ("notes.txt", ("D:" + "/AI-" + "Home/private").encode("utf-16-le"), 1),
            ("Backups/x", "fixture", 1),
            (".ENV", "fixture", 1),
            ("skills/中文 技能/SKILL.md", "heading\n" + r"C:" + r"\Users\18480\private", 1),
            ("skills/中文 技能/SKILL.md", "heading\n" + "sk-" + "a" * 24, 1),
            ("skills/中文 技能/SKILL.md", "# A portable skill\n", 0),
        ):
            with self.subTest(name=name, expected=expected), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                for relative in (".githooks/pre-commit", "tools/sync_github.py"):
                    target = root / relative
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(source / relative, target)
                runtime = root / ".local/runtime.json"
                runtime.parent.mkdir()
                runtime.write_text(json.dumps({"python": sys.executable}), encoding="utf-8")
                subprocess.run(["git", "init", "--quiet"], cwd=root, env=environment, check=True)
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(staged if isinstance(staged, bytes) else staged.encode("utf-8"))
                subprocess.run(["git", "add", "-f", "--", name], cwd=root, env=environment, check=True)
                path.write_text("Different unstaged content\n", encoding="utf-8")
                result = subprocess.run(
                    ["git", "-c", "alias.run-hook=!sh .githooks/pre-commit", "run-hook"],
                    cwd=root, env=environment, capture_output=True, encoding="utf-8", timeout=30,
                )
                self.assertEqual(result.returncode, expected, result.stderr)
                if expected:
                    line = 2 if name.endswith(".md") else 1
                    self.assertIn(f"{name}:{line}:", result.stderr)


if __name__ == "__main__":
    unittest.main()
