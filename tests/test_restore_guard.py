import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from restore_guard import main, receipt_hashes, snapshot, write_restore

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"


class RestoreGuardTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def args(self, archive, active, output):
        return ["--archive", str(EXAMPLES / archive), "--active", str(EXAMPLES / active),
                "--promotion-receipt", str(EXAMPLES / "promotion-receipt.md"), "--output", str(output)]

    def test_matching_and_mismatching_baselines(self):
        for archive, active, code, mismatch in [
            ("archive", "active", 0, []),
            ("edited-archive", "active", 1, ["archive"]),
            ("archive", "changed-active", 1, ["active"]),
            ("edited-archive", "changed-active", 1, ["archive", "active"]),
        ]:
            with self.subTest(archive=archive, active=active):
                output = self.root / (archive + "-" + active)
                args = self.args(archive, active, output)
                result = subprocess.run([sys.executable, str(ROOT / "restore_guard.py"), *args],
                                        capture_output=True, text=True, check=False)
                self.assertEqual(result.returncode, code, result.stderr)
                report = json.loads(result.stdout)
                self.assertEqual([item["source"] for item in report["mismatches"]], mismatch)
                self.assertEqual(report["status"], "blocked" if code else "restore_ready")
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(main(self.args(archive, active, self.root / (archive + active))), code)
                self.assertEqual(json.loads(out.getvalue()), report)
                self.assertEqual(output.exists(), code == 0)
                if not code:
                    for original in (EXAMPLES / "archive").glob("*.json"):
                        self.assertEqual((output / "restored-baseline" / original.name).read_bytes(),
                                         original.read_bytes())
                    self.assertEqual(json.loads((output / "verdict.json").read_text()), report)
                    text = (output / "receipt.md").read_text()
                    self.assertIn("**RESTORE READY**", text)
                    self.assertIn(report["archived_baseline_sha256"], text)
                    self.assertIn(report["promotion_receipt_sha256"], text)

    def test_invalid_and_ambiguous_receipts(self):
        original = (EXAMPLES / "promotion-receipt.md").read_bytes()
        self.assertEqual(receipt_hashes(original), receipt_hashes(original.replace(b"\n", b"\r\n")))
        for raw, message in [
            (b"# Other receipt", "successful Baseline Promoter receipt"),
            (original.replace(b"**PROMOTED**", b"**BLOCKED**"), "successful Baseline Promoter receipt"),
            (original.replace(b"# Cutover baseline promotion receipt", b"# Unknown"), "successful Baseline Promoter receipt"),
            (original.replace(b"Previous baseline SHA-256", b"Different SHA-256"), "previous baseline hash"),
            (original.replace(b"New baseline SHA-256", b"Previous baseline SHA-256"), "previous baseline hash"),
            (original.replace(b"New baseline SHA-256", b"Different SHA-256"), "new baseline hash"),
        ]:
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                receipt_hashes(raw)

    def test_invalid_directories_files_and_output(self):
        with self.assertRaisesRegex(ValueError, "directory does not exist"):
            snapshot(self.root / "missing")
        with self.assertRaisesRegex(ValueError, "no JSON reports"):
            snapshot(self.root)
        (self.root / "link.json").symlink_to(EXAMPLES / "archive/summary.json")
        with self.assertRaisesRegex(ValueError, "regular JSON report"):
            snapshot(self.root)
        for output in (self.root, EXAMPLES / "archive/restore"):
            with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
                self.assertEqual(main(self.args("archive", "active", output)), 2)
            self.assertEqual(out.getvalue(), "")
            self.assertIn("output must be new", err.getvalue())

    def test_incomplete_export_is_removed(self):
        output = self.root / "partial"
        with patch("restore_guard.shutil.copytree", side_effect=OSError("failed write")):
            with self.assertRaisesRegex(OSError, "failed write"):
                write_restore(output, EXAMPLES / "archive", {})
        self.assertFalse(output.exists())
