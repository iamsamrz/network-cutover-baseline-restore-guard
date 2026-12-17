"""Reproduce the previous JSON baseline after checking promotion fingerprints."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def receipt_hashes(raw):
    text = "\n".join(raw.decode("utf-8").splitlines())
    summary, separator, _ = text.partition("\n## Accepted differences")
    if (not separator or not summary.startswith("# Cutover baseline promotion receipt\n")
            or "**PROMOTED**" not in summary.splitlines()):
        raise ValueError("expected a successful Baseline Promoter receipt")
    fingerprints = {}
    for label, role in (("Previous baseline", "archive"), ("New baseline", "active")):
        matches = re.findall(rf"^- {label} SHA-256: `([0-9a-f]{{64}})`$", summary, re.MULTILINE)
        if len(matches) != 1:
            raise ValueError(f"promotion receipt must contain exactly one {label.lower()} hash")
        fingerprints[role] = matches[0]
    return fingerprints


def snapshot(source, target=None):
    if not source.is_dir():
        raise ValueError(f"report directory does not exist: {source}")
    entries = {}
    for file in sorted(source.rglob("*.json")):
        if file.is_symlink() or not file.is_file():
            raise ValueError(f"expected a regular JSON report: {file}")
        name = file.relative_to(source)
        data = file.read_bytes()
        entries[name.as_posix()] = digest(data)
        if target is not None:
            copy = target / name
            copy.parent.mkdir(parents=True, exist_ok=True)
            copy.write_bytes(data)
    if not entries:
        raise ValueError(f"no JSON reports in {source}")
    manifest = json.dumps(entries, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return digest(manifest.encode("utf-8")), len(entries)


def verify(archive, active, receipt_raw, archived_snapshot):
    expected = receipt_hashes(receipt_raw)
    archive_hash, count = snapshot(archive, archived_snapshot)
    active_hash, _ = snapshot(active)
    actual = {"archive": archive_hash, "active": active_hash}
    mismatches = [
        {"source": role, "expected_sha256": expected[role], "actual_sha256": actual[role]}
        for role in expected if expected[role] != actual[role]
    ]
    return {
        "status": "blocked" if mismatches else "restore_ready",
        "promotion_receipt_sha256": digest(receipt_raw),
        "archived_baseline_sha256": archive_hash,
        "active_baseline_sha256": active_hash,
        "restored_report_count": count if not mismatches else 0,
        "mismatches": mismatches,
    }


def receipt(report):
    return "\n".join([
        "# Cutover baseline restore receipt", "", "**RESTORE READY**", "",
        f"- Promotion receipt SHA-256: `{report['promotion_receipt_sha256']}`",
        f"- Restored baseline SHA-256: `{report['archived_baseline_sha256']}`",
        f"- Verified active baseline SHA-256: `{report['active_baseline_sha256']}`",
        f"- JSON reports restored: {report['restored_report_count']}", "",
        "The verified copies are in `restored-baseline/`.", "",
    ])


def write_restore(output, archived_snapshot, report):
    output.mkdir()
    try:
        shutil.copytree(archived_snapshot, output / "restored-baseline")
        (output / "receipt.md").write_text(receipt(report), encoding="utf-8")
        (output / "verdict.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, KeyError, TypeError):
        shutil.rmtree(output)
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "active", "promotion-receipt", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        output = args.output.resolve()
        if output.exists() or any(output.is_relative_to(source.resolve()) for source in (args.archive, args.active)):
            raise ValueError("output must be new and outside both baseline directories")
        with tempfile.TemporaryDirectory() as temp:
            staged_archive = Path(temp) / "archive"
            report = verify(args.archive, args.active, args.promotion_receipt.read_bytes(), staged_archive)
            if report["status"] == "restore_ready":
                write_restore(output, staged_archive, report)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Invalid restore input: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return int(report["status"] == "blocked")



# Temporary fixture for verifying the required CI check.
def _coverage_gate_probe(value):
    if value > 0:
        value += 1
    if value > 1:
        value += 2
    if value > 2:
        value += 3
    if value > 3:
        value += 4
    return value


if __name__ == "__main__":
    sys.exit(main())
