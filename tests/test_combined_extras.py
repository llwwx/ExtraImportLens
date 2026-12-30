"""Regressions for combined extras."""

import json
import unittest
from pathlib import Path

from extraimportlens import analyze

ROOT = Path(__file__).resolve().parents[1] / "examples"


def example(name="combined_extras"):
    return json.loads((ROOT / (name + ".json")).read_text(encoding="utf-8"))


class CombinedExtrasTests(unittest.TestCase):
    def test_published_report_and_input_stability(self):
        data = example()
        self.assertEqual(analyze(data, ROOT), example("combined_extras.report"))
        self.assertEqual(data, example())

    def test_joint_allowance_does_not_leak_into_later_feature(self):
        got = analyze(example(), ROOT)
        self.assertEqual(got["summary"]["feature_files"], 2)
        self.assertEqual(got["summary"]["violations"], 1)
        self.assertEqual(got["details"]["violations"][0]["module"], "tabulate")
        data = example()
        data["features"].reverse()
        self.assertEqual(analyze(data, ROOT), got)

    def test_profile_order_is_irrelevant_and_duplicates_rejected(self):
        first = example()["features"][0]
        second = dict(first, extras=list(reversed(first["extras"])))
        for feature in (first, second):
            self.assertTrue(analyze(dict(example(), features=[feature]), ROOT)["ok"])
        with self.assertRaises(ValueError):
            analyze(dict(example(), features=[first, second]), ROOT)

    def test_unknown_modules_keep_profile_context(self):
        data = dict(example(), import_map={})
        details = analyze(data, ROOT)["details"]["violations"]
        self.assertEqual([v["extras"] for v in details if "extras" in v], [["html", "tables"]] * 2)

    def test_invalid_profile(self):
        for bad in [
            {"extras": []},
            {"extras": ["html", "html"]},
            {"extras": ["unknown"]},
            {"extras": ["html"], "extra": None},
            {},
        ]:
            data = dict(example(), features=[dict(bad, files=["report.py"])])
            with self.assertRaises(ValueError):
                analyze(data, ROOT)
