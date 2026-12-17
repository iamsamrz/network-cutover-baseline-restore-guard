# Changelog

## Unreleased

## [v1.0.0](https://github.com/iamsamrz/network-cutover-baseline-restore-guard/releases/tag/v1.0.0)

- Restore archived JSON reports only when the archive and current active baseline match a trusted Baseline Promoter receipt. Export a Markdown receipt and JSON verdict.
- Add a fictional two-site demo covering a valid restore, an edited archive, and a changed active baseline.

Try the valid restore from the release checkout:

```bash
python3 restore_guard.py --archive examples/archive --active examples/active \
  --promotion-receipt examples/promotion-receipt.md --output restored
```
