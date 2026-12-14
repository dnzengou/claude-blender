"""Subprocess smoke tests for the CLI entry point.

Importing blender_gen never builds the argparse parser, so a duplicate
option string used to pass `unittest discover` and CI. These tests start
the real script.
"""
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import blender_gen as bg  # noqa: E402


def _run(args):
    env = os.environ.copy()
    env.pop("BLENDER_GEN_PROVIDER", None)
    for cfg in bg.PROVIDERS.values():
        env.pop(cfg["key_env"], None)
    return subprocess.run(
        [sys.executable, str(ROOT / "blender_gen.py"), *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        env=env,
        timeout=30,
    )


def _combined(proc):
    return proc.stdout + proc.stderr


class TestCliSmoke(unittest.TestCase):
    def assertNoStartupCrash(self, proc):
        combined = _combined(proc)
        self.assertNotIn("Traceback", combined)
        self.assertNotIn("ArgumentError", combined)
        self.assertNotIn("conflicting option string", combined)
        return combined

    def test_help(self):
        proc = _run(["--help"])
        combined = self.assertNoStartupCrash(proc)
        self.assertEqual(proc.returncode, 0, combined)
        self.assertIn("--version", proc.stdout)
        self.assertIn("--doctor", proc.stdout)

    def test_version_prints_package_version(self):
        proc = _run(["--version"])
        combined = self.assertNoStartupCrash(proc)
        self.assertEqual(proc.returncode, 0, combined)
        self.assertIn(bg.__version__, combined)

    def test_list_demos(self):
        proc = _run(["--list-demos"])
        combined = self.assertNoStartupCrash(proc)
        self.assertEqual(proc.returncode, 0, combined)
        self.assertIn("earth", proc.stdout)

    def test_doctor_without_api_key(self):
        proc = _run(["--doctor"])
        combined = self.assertNoStartupCrash(proc)
        # Keys are stripped above. A diagnostic failure exits 1; that is
        # success for this smoke. Exit 2 would be argparse.
        self.assertEqual(proc.returncode, 1, combined)

    def test_dry_run_prompt(self):
        proc = _run(["a torus", "--dry-run"])
        combined = self.assertNoStartupCrash(proc)
        self.assertEqual(proc.returncode, 0, combined)
        self.assertIn("[DRY RUN]", proc.stderr)
        self.assertIn("a torus", proc.stderr)
