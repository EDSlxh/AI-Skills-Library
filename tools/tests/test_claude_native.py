"""The Claude compatibility rule is restricted to original paths and bytes."""
import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from skills_ref import validate as validate_skill

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("validate_library", ROOT / "tools/validate_library.py")
VALIDATOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VALIDATOR)
HANDOFF = "skills/handoff/SKILL.md"


class ClaudeNativeTests(unittest.TestCase):
    def test_all_exact_entries_and_original_hints_are_preserved(self):
        self.assertEqual(len(VALIDATOR.CLAUDE_NATIVE_ENTRIES), 14)
        hints = {}
        for rel, (digest, hint) in VALIDATOR.CLAUDE_NATIVE_ENTRIES.items():
            entry = ROOT / rel
            with self.subTest(path=rel):
                raw = entry.read_bytes()
                self.assertEqual(hashlib.sha256(raw).hexdigest(), digest)
                self.assertIn(b"\ndisable-model-invocation: true\n", raw)
                self.assertEqual(VALIDATOR.validate_entry(ROOT, entry.parent, entry, validate_skill), [])
                self.assertEqual(entry.read_bytes(), raw)
                if hint:
                    hints[rel] = hint
                    self.assertIn(f'argument-hint: "{hint}"'.encode(), raw)
        self.assertEqual(set(hints), {HANDOFF, "skills/teach/SKILL.md"})

    def test_file_changes_and_other_paths_are_rejected(self):
        original = (ROOT / HANDOFF).read_bytes()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            for rel, data in ((HANDOFF, original + b"\n"), ("other/handoff/SKILL.md", original)):
                entry = root / rel
                entry.parent.mkdir(parents=True)
                entry.write_bytes(data)
                self.assertTrue(VALIDATOR.validate_entry(root, entry.parent, entry, validate_skill))

    def test_projection_checks_grammar_even_with_a_matching_pin(self):
        raw = (ROOT / HANDOFF).read_text(encoding="utf-8")
        hint = VALIDATOR.CLAUDE_NATIVE_ENTRIES[HANDOFF][1]
        field = "disable-model-invocation: true"
        cases = [
            raw.replace(field, "disable-model-invocation: false"),
            raw.replace(field, 'disable-model-invocation: "true"'),
            raw.replace(field, field + "\n" + field),
            raw.replace(field, field + "\nunknown-field: true"),
            raw.replace(field, field + "\nhooks:\n  PreToolUse: inert"),
            raw.replace(field, field + "\nuser-invocable: true"),
            raw.replace(f'argument-hint: "{hint}"', 'argument-hint: ""'),
        ]
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            entry = root / HANDOFF
            entry.parent.mkdir(parents=True)
            for index, bad in enumerate(cases):
                with self.subTest(case=index):
                    encoded = bad.encode()
                    entry.write_bytes(encoded)
                    with patch.dict(VALIDATOR.CLAUDE_NATIVE_ENTRIES,
                                    {HANDOFF: (hashlib.sha256(encoded).hexdigest(), hint)}):
                        self.assertTrue(VALIDATOR.validate_entry(root, entry.parent, entry, validate_skill))

    def test_regular_package_still_uses_strict_validation(self):
        entry = ROOT / "skills/concise-gemini-coding/SKILL.md"
        self.assertEqual(VALIDATOR.validate_entry(ROOT, entry.parent, entry, validate_skill), [])
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            invalid = root / "skills/plain/SKILL.md"
            invalid.parent.mkdir(parents=True)
            invalid.write_text("---\nname: plain\ndescription: Fixture\nunknown-field: true\n---\n")
            self.assertTrue(VALIDATOR.validate_entry(root, invalid.parent, invalid, validate_skill))


if __name__ == "__main__":
    unittest.main()
