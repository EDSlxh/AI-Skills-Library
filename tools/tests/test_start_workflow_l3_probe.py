"""Regression tests for the L3 deployment contract and version discriminator."""

import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[2] / "skills/start-workflow/scripts/probe_l3.py"
SPEC = importlib.util.spec_from_file_location("probe_l3", SCRIPT)
PROBE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PROBE)


class L3DependencyProbeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.bench = root / "bench"
        self.bench.mkdir()
        self.manifest = self.bench / "ssot.json"
        self.manifest.write_bytes(b'{"fixture": true}\r\n')
        self.runner_import = self.bench / "dependency.py"
        self.runner_import.write_bytes(b"# fixture\n")
        self.config = root / "config.json"
        lock = root / "lock.json"
        lock.write_text(json.dumps({"workflow_benchmarks_root": {"files": {
            "ssot.json": hashlib.sha256(b'{"fixture": true}\n').hexdigest(),
            "dependency.py": hashlib.sha256(b"# fixture\n").hexdigest(),
        }}}), encoding="utf-8")
        lock_patch = patch.object(PROBE, "LOCK", lock)
        lock_patch.start()
        self.addCleanup(lock_patch.stop)

    def configure(self, version):
        self.config.write_text(json.dumps({
            "schema_version": version, "workflow_benchmarks_root": "bench",
        }), encoding="utf-8-sig")

    def test_schema_rejects_boolean_fractional_and_string_aliases(self):
        self.configure(1)
        self.assertEqual(PROBE.probe(self.config), [])
        for invalid in (True, 1.0, "1"):
            with self.subTest(version=invalid):
                self.configure(invalid)
                self.assertEqual(PROBE.probe(self.config), [
                    "L3 configuration requires schema_version to be the JSON integer 1",
                ])

    def test_without_governance_manifest_and_import_at_pinned_bytes_probe_fails(self):
        self.configure(1)
        self.assertEqual(PROBE.probe(self.config), [])
        self.manifest.write_bytes(b'{"fixture": false}\n')
        self.runner_import.unlink()
        self.assertEqual(PROBE.probe(self.config), [
            "workflow_benchmarks_root: pinned bytes differ for ssot.json",
            "workflow_benchmarks_root: missing or out-of-root file dependency.py",
        ])


if __name__ == "__main__":
    unittest.main()
