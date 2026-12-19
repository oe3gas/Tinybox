"""tools/update_aprs_data.py: tocalls.yaml -> the device tables, checked strictly."""

from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "update_aprs_data", Path(__file__).resolve().parent.parent / "tools" / "update_aprs_data.py")
upd = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(upd)


def doc(n: int = 250, **extra) -> dict:
    tocalls = [{"tocall": f"APX{i:03d}", "vendor": "V", "model": f"M{i}"} for i in range(n)]
    d = {"tocalls": tocalls + [{"tocall": "APZ*", "vendor": "Unknown", "model": "Experimental"}],
         "mice": [{"suffix": "_ ", "vendor": "Yaesu", "model": "VX-8"}],
         "micelegacy": [{"prefix": ">", "suffix": "=", "vendor": "Kenwood", "model": "TH-D72"},
                        {"prefix": ">", "model": "TH-D7"}]}
    d.update(extra)
    return d


class UpdateAprsDataTest(unittest.TestCase):
    def test_convert(self) -> None:
        out = upd.convert(doc())
        self.assertEqual(out["tocalls"][-1], ["APZ*", "Unknown Experimental"])
        self.assertEqual(out["mice"], [["_ ", "Yaesu VX-8"]])
        self.assertEqual(out["micelegacy"], [[">", "=", "Kenwood TH-D72"], [">", "", "TH-D7"]])

    def test_rejects_bad_data(self) -> None:
        for bad in (doc(10),                                            # too short
                    doc(mice=None),                                     # table missing
                    doc(tocalls=[{"tocall": "AP<script>", "model": "x"}] * 300),
                    doc(tocalls=[{"tocall": "APX001", "model": "a\x1b[2J"}] * 300)):
            with self.assertRaises(ValueError):
                upd.convert(bad)


if __name__ == "__main__":
    unittest.main()
