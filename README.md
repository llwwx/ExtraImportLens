<div align="center">

<img src="assets/banner.svg" alt="ExtraImportLens · Catch undeclared optional imports in installable package extras." width="100%">

**Catch undeclared optional imports in installable package extras.**

<img src="assets/badges.svg" alt="Python 3.11+, no dependencies, v0.1.0, Ruff 0.17.8, 0BSD" height="22">

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/ExtraImportLens/actions/workflows/ci.yml)

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

</div>

## One minute · A full install can hide a broken extra

[report.py](examples/report.py) imports Jinja2 and tabulate. It passes under `"extras":["tables","html"]`, but a user who installs only `html` would lack tabulate. Check the same file under both profiles.

Run from the checkout with Python 3.11+. No install needed.

```bash
python extraimportlens.py examples/combined_extras.json --json
```

[Input](examples/combined_extras.json) · [Full report](examples/combined_extras.report.json) · Exit `1` · `details.violations`

```json
[
  {
    "file": "report.py",
    "line": 4,
    "module": "tabulate",
    "extra": "html",
    "reason": "undeclared_dependency"
  }
]
```

Each feature names either `extra` (one name or null for the base install) or `extras` (nonempty list). Names must match [optional dependencies](examples/profiles.toml) exactly. Profile order is irrelevant. Base dependencies plus only the selected extras are visible. The audit parses source and declared requirements without installing them or evaluating environment markers.

## Why ExtraImportLens?

- A feature imports an undeclared package.
- Import and distribution names differ.
- A base install relies on an optional extra.

<img src="assets/concept.svg" alt="Compare clean and flagged examples · violations" width="100%">

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python extraimportlens.py examples/clean.json
python -m pip install .
extraimportlens examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
extraimportlens examples/flagged.json
```

<img src="assets/demo.svg" alt="ExtraImportLens terminal output for both fixtures, exit codes 0 and 1" width="100%">

## How it works

Parse Python syntax trees without importing the files. Map each absolute import root to a distribution and compare its normalized name with the selected dependency set. Report unmapped modules and missing declarations with file names and line numbers.

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

```python
import json
from pathlib import Path
from extraimportlens import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["pyproject"] = "without.toml"
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

Expected summary

```json
{
  "feature_files": 1,
  "checked_imports": 1,
  "violations": 1
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
extraimportlens examples/clean.json --json > report.json
```

## Input and output

Set `pyproject` to a TOML file with static dependencies. Each entry in `features` requires a nonempty `files` list and either `extra` or `extras`. Use relative UTF-8 files under the input directory, each at most 2,000,000 bytes. Map roots in `import_map` and list local names in `local_modules`. Standard library names come from `sys.stdlib_module_names`.

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `pyproject` | `with.toml` | `without.toml` |
| `features` | array (1) | array (1) |
| `import_map` | object (1) | object (1) |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `feature_files` | `1` | `1` |
| `checked_imports` | `1` | `1` |
| `violations` | `0` | `1` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
extraimportlens [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

Conditional imports and imports under `TYPE_CHECKING` count. Dynamic dependency declarations are rejected. Dynamic imports and transitive dependencies are outside the scan. Only distribution names are read from requirements, so PEP 508 markers are not evaluated.

## Reference

The [Python packaging guide](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/) describes optional dependency groups. Test each supported combination in a clean environment after the static check.

## Development

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
