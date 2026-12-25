# ExtraImportLens

**Catch undeclared optional imports in installable package extras.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Why

Parse selected Python source using AST without importing it; map explicit top-level import roots to distribution names and compare with static pyproject dependencies for a declared feature extra. Report concrete import locations and missing declarations.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
extraimportlens examples/clean.json
extraimportlens examples/flagged.json --json
```

Or run without installing: `python extraimportlens.py examples/clean.json`.

## Input contract

pyproject relative file; features [{extra,files:[paths]}] (extra null for base); import_map object import root->distribution; local_modules explicit names. Standard library names recognized by sys.stdlib_module_names. See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from extraimportlens import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
feature_files: 1
checked_imports: 1
violations: 0
exit: 0
```
### Flagged fixture

```text
feature_files: 1
checked_imports: 1
violations: 1
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Limits

Static direct imports only, conservative: conditional and type-checking imports included, dynamic imports and transitive dependencies not inferred. PEP 508 markers are not evaluated; requirements parsed for distribution names only.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.

## Reference

Optional dependency groups are defined in the [Python packaging guide](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/). Static analysis complements, not replaces, clean-environment tests.
