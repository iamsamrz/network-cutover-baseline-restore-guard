# Network Cutover Baseline Restore Guard

[![Tests](https://github.com/iamsamrz/network-cutover-baseline-restore-guard/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/iamsamrz/network-cutover-baseline-restore-guard/actions/workflows/tests.yml)
[![Latest release](https://img.shields.io/github/v/release/iamsamrz/network-cutover-baseline-restore-guard)](https://github.com/iamsamrz/network-cutover-baseline-restore-guard/releases/latest)
[![MIT license](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue)](#quick-start)
[![Coverage](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fiamsamrz%2Fnetwork-cutover-baseline-restore-guard%2Fcoverage-badge%2Fcoverage-badge.json)](https://github.com/iamsamrz/network-cutover-baseline-restore-guard/actions/workflows/tests.yml)

Prepare a restore of the previous JSON baseline after a cutover baseline promotion. The guard compares the archived and active reports against the SHA-256 fingerprints in a trusted [Baseline Promoter](https://github.com/iamsamrz/network-cutover-baseline-promoter) receipt. Review the exported copy before switching any live baseline.

## Quick start

From the repository root with Python 3.9 or later:

```bash
python3 restore_guard.py \
  --archive examples/archive \
  --active examples/active \
  --promotion-receipt examples/promotion-receipt.md \
  --output restored
```

The fictional two-site restore writes byte-identical JSON reports to `restored/restored-baseline/`, plus `restored/receipt.md` and `restored/verdict.json`. Use a new output directory for each successful run.

| Case | Change to the command | Expected result |
| --- | --- | --- |
| Verified restore | Use the command above | Exit 0 with `restore_ready` |
| Edited archive | Use `--archive examples/edited-archive` | Exit 1 with an `archive` mismatch |
| Changed active baseline | Use `--active examples/changed-active` | Exit 1 with an `active` mismatch |

Use a fresh output path when testing a blocked case. The CLI prints a JSON verdict to stdout and creates no restore output when blocked. Invalid input or an output error produces an error on stderr and exits 2.

The fingerprint covers relative JSON paths and exact report bytes, so formatting edits also change it. The receipt is the trust anchor. Keep it in an independently trusted location and quiesce writers during verification. The CLI stages a restore copy and leaves input directories untouched.

[Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)
