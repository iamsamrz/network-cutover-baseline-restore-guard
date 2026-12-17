# Contributing

Run the tests from the repository root with Python 3.9 or later.

```bash
python -m unittest discover -s tests -v
```

For the CI coverage check, use Python 3.14.

```bash
python -m pip install coverage==7.15.4
python -m coverage run -m unittest discover -s tests -v
python -m coverage combine
python -m coverage report --fail-under=95
```

CI also reproduces the two-site promotion with the released Baseline Promoter and checks the restore and both blocked cases. Add user-facing changes under [Unreleased](CHANGELOG.md#unreleased).
