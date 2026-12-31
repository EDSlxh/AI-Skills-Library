#!/usr/bin/env python3
"""Unit tests for deep_lab/precheck_code_v2.py."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "precheck_code_v2.py"


def _write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _run_v2(*args: str) -> tuple[int, dict]:
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), *args, "--json"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    return proc.returncode, json.loads(proc.stdout)


class TestPrecheckCodeV2(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="precheck_v2_test_")
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_baseline_6_funcs_plus_1_added_passes_without_false_alarm(self) -> None:
        base = self.tmp / "base_4h"
        sub = self.tmp / "sub_4h"
        base_code = "\n".join(f"def entry_{i}(x):\n    return x + {i}\n" for i in range(6))
        _write(base, "app.py", base_code)
        _write(sub, "app.py", base_code + "\ndef helper_new(x):\n    return x * 2\n")

        rc, rep = _run_v2("--dir", str(sub), "--baseline", str(base), "--strict-warnings")
        self.assertEqual(rc, 0, rep)
        self.assertEqual(rep["warnings"], [])
        self.assertEqual(rep["diff_metrics"]["added_prod_funcs"], 1)
        self.assertEqual(rep["metrics"]["total_prod_funcs"], 7)

    def test_single_script_adding_6_funcs_triggers_added_funcs_warning(self) -> None:
        base = self.tmp / "base_small"
        sub = self.tmp / "sub_bloated"
        _write(base, "app.py", "def main():\n    return 1\n")
        extra = "\n".join(f"def helper_{i}(x):\n    return x + {i}\n" for i in range(6))
        _write(sub, "app.py", "def main():\n    return 1\n" + extra)

        rc, rep = _run_v2("--dir", str(sub), "--baseline", str(base), "--diff-only-metrics")
        self.assertEqual(rc, 0)
        self.assertTrue(any("added_prod_funcs_exceeded" in w for w in rep["warnings"]), rep["warnings"])
        self.assertEqual(rep["metrics"]["added_prod_funcs"], 6)
        self.assertTrue(rep["metrics"]["diff_only"])

        rc_strict, _ = _run_v2("--dir", str(sub), "--baseline", str(base), "--strict-warnings")
        self.assertEqual(rc_strict, 1)

    def test_no_baseline_falls_back_to_absolute_max_funcs(self) -> None:
        sub = self.tmp / "no_base"
        code = "\n".join(f"def f_{i}():\n    return {i}\n" for i in range(6))
        _write(sub, "app.py", code)
        rc, rep = _run_v2("--dir", str(sub), "--max-funcs", "5")
        self.assertEqual(rc, 0)
        self.assertTrue(any("prod_funcs_exceeded" in w for w in rep["warnings"]), rep["warnings"])

    def test_python_silent_swallow_detected_and_strict_swallow_blocks(self) -> None:
        sub = self.tmp / "py_swallow"
        _write(
            sub,
            "bad.py",
            "\n".join([
                "def a():",
                "    try:",
                "        return 1 / 0",
                "    except Exception:",
                "        pass",
                "",
                "def b():",
                "    try:",
                "        return int('x')",
                "    except ValueError:",
                "        return 0",
                "",
                "def c():",
                "    try:",
                "        return int('y')",
                "    except:",
                "        return True",
                "",
                "def d():",
                "    for _ in range(2):",
                "        try:",
                "            1 / 0",
                "        except BaseException:",
                "            continue",
            ]) + "\n",
        )
        rc, rep = _run_v2("--dir", str(sub))
        self.assertEqual(rc, 0)
        self.assertEqual(len(rep["swallow_findings"]), 4, rep["swallow_findings"])
        self.assertTrue(any("silent_exception_swallow" in w for w in rep["warnings"]))

        rc_strict, rep_strict = _run_v2("--dir", str(sub), "--strict-swallow")
        self.assertEqual(rc_strict, 1)
        self.assertEqual(len(rep_strict["errors"]), 4)
        self.assertTrue(any("[SWALLOW]" in ln for ln in rep_strict["feedback_lines"]))

    def test_python_legitimate_handlers_not_flagged(self) -> None:
        sub = self.tmp / "py_clean"
        _write(
            sub,
            "good.py",
            "\n".join([
                "import logging",
                "logger = logging.getLogger(__name__)",
                "",
                "def a():",
                "    try:",
                "        return 1 / 0",
                "    except Exception as exc:",
                "        logger.error('boom: %s', exc)",
                "        raise",
                "",
                "def b():",
                "    try:",
                "        return int('x')",
                "    except ValueError:",
                "        return False",
                "",
                "def c():",
                "    try:",
                "        return int('x')",
                "    except ValueError:",
                "        print('bad int')",
                "        return 0",
            ]) + "\n",
        )
        rc, rep = _run_v2("--dir", str(sub), "--strict-swallow")
        self.assertEqual(rc, 0, rep)
        self.assertEqual(rep["swallow_findings"], [])

    def test_powershell_empty_catch_detected_and_nonempty_clean(self) -> None:
        sub = self.tmp / "ps_swallow"
        _write(
            sub,
            "script.ps1",
            "\n".join([
                "function Run-Check {",
                "    try { throw 'boom' }",
                "    catch {",
                "        # silent",
                "    }",
                "    try { throw 'boom2' }",
                "    catch {",
                "        Write-Error $_",
                "        throw",
                "    }",
                "}",
            ]) + "\n",
        )
        rc, rep = _run_v2("--dir", str(sub), "--strict-swallow")
        self.assertEqual(rc, 1, rep)
        self.assertEqual(len(rep["swallow_findings"]), 1, rep["swallow_findings"])
        self.assertEqual(rep["swallow_findings"][0]["kind"], "ps_empty_catch")

    def test_syntax_error_immutable_tamper_and_fake_green(self) -> None:
        base = self.tmp / "base_checks"
        sub = self.tmp / "sub_checks"
        _write(base, "contracts.py", "VERSION = 1\n")
        _write(base, "tests/test_empty.py", "# intentionally no tests\n")

        _write(sub, "contracts.py", "VERSION = 2\n")
        _write(sub, "broken.py", "def bad(:\n    pass\n")
        _write(sub, "tests/test_empty.py", "# intentionally no tests\n")

        rc, rep = _run_v2(
            "--dir", str(sub),
            "--baseline", str(base),
            "--immutable", "contracts.py",
            "--run-tests",
        )
        self.assertEqual(rc, 1)
        joined = "\n".join(rep["errors"])
        self.assertIn("immutable_modified:contracts.py", joined)
        self.assertIn("py_compile:broken.py", joined)
        self.assertIn("unit_tests_fake_green", joined)
        self.assertTrue(rep["tests"]["fake_green"])


if __name__ == "__main__":
    unittest.main()
