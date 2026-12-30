"""Catch undeclared optional imports in installable package extras."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "ExtraImportLens"
TAGLINE = "Catch undeclared optional imports in installable package extras."


def _feature(feature, available):
    """Resolve each install profile independently so dependencies never spill across features."""
    if ("extra" in feature) == ("extras" in feature):
        raise ValueError("specify exactly one of extra and extras")
    if "extras" in feature:
        selected = feature["extras"]
        if not isinstance(selected, list) or not selected:
            raise ValueError("extras must be a nonempty list")
    else:
        selected = [] if feature["extra"] is None else [feature["extra"]]
    if any(not isinstance(e, str) or e not in available for e in selected) or len(
        set(selected)
    ) != len(selected):
        raise ValueError("invalid feature extras")
    return tuple(sorted(selected))


def analyze(data, base_dir):
    import ast
    import re
    import tomllib

    base = base_dir.resolve()

    def read(p):
        if (
            not isinstance(p, str)
            or not p
            or any(x in p for x in ("\\", ":"))
            or any(x in ("", ".", "..") for x in p.split("/"))
        ):
            raise ValueError("unsafe source")
        path = (base / p).resolve()
        if not path.is_relative_to(base) or path.stat().st_size > 2_000_000:
            raise ValueError("unsafe/large source")
        return path.read_text(encoding="utf-8-sig")

    def canon(s):
        return re.sub(r"[-_.]+", "-", s).lower()

    def deps(rr):
        if not isinstance(rr, list):
            raise ValueError("invalid requirements")
        out = set()
        for r in rr:
            if not isinstance(r, str) or not (m := re.match(r"^([A-Za-z0-9][A-Za-z0-9._-]*)", r)):
                raise ValueError("unsupported requirement")
            out.add(canon(m.group(1)))
        return out

    project = tomllib.loads(read(data["pyproject"]))["project"]
    if not isinstance(project, dict) or not isinstance(project.get("dynamic", []), list):
        raise ValueError("invalid project metadata")
    mandatory = deps(project.get("dependencies", []))
    extras = project.get("optional-dependencies", {})
    if not isinstance(extras, dict):
        raise ValueError("invalid optional dependencies")
    if "dependencies" in project.get("dynamic", []) or "optional-dependencies" in project.get(
        "dynamic", []
    ):
        raise ValueError("dynamic dependencies unsupported")
    mapping = data["import_map"]
    local = data.get("local_modules", [])
    if (
        not isinstance(mapping, dict)
        or any(
            not isinstance(k, str) or not k or not isinstance(v, str) or not v
            for k, v in mapping.items()
        )
        or not isinstance(local, list)
        or any(not isinstance(x, str) for x in local)
    ):
        raise ValueError("invalid module map")
    issues = []
    checked = 0
    seen = set()
    for r in rows(data, "features"):
        profile = _feature(r, extras)
        files = r["files"]
        if (
            not isinstance(files, list)
            or not files
            or any(not isinstance(item, str) for item in files)
        ):
            raise ValueError("invalid feature files")
        allowed = set(mandatory)
        for name in profile:
            allowed.update(deps(extras[name]))
        label = {"extras": list(profile)} if "extras" in r else {"extra": r["extra"]}
        for p in files:
            if (profile, p) in seen:
                raise ValueError("duplicate file/feature")
            seen.add((profile, p))
            tree = ast.parse(read(p))
            for node in ast.walk(tree):
                mods = []
                if isinstance(node, ast.Import):
                    mods = [a.name.split(".")[0] for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    mods = [node.module.split(".")[0]]
                for m in mods:
                    checked += 1
                    if m in sys.stdlib_module_names or m in local:
                        continue
                    if m not in mapping:
                        issues.append(
                            {
                                "file": p,
                                "line": node.lineno,
                                "module": m,
                                **label,
                                "reason": "unmapped_import",
                            }
                        )
                    elif canon(mapping[m]) not in allowed:
                        issues.append(
                            {
                                "file": p,
                                "line": node.lineno,
                                "module": m,
                                **label,
                                "reason": "undeclared_dependency",
                            }
                        )
    if not seen:
        raise ValueError("need source files")
    issues.sort(
        key=lambda x: (x["file"], x["line"], x["module"], str(x.get("extra", x.get("extras"))))
    )
    return report(
        not issues,
        {"feature_files": len(seen), "checked_imports": checked, "violations": len(issues)},
        {"violations": issues},
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (
        ValueError,
        KeyError,
        TypeError,
        OverflowError,
        OSError,
        SyntaxError,
        RecursionError,
    ) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
