#!/usr/bin/env python3
"""Unit checks for the judge scripts that need no browser and no judge.

    python3 scripts/judge_selftest.py
"""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import judge_packet  # noqa: E402
import judge_pair  # noqa: E402


class StylesheetLinks(unittest.TestCase):
    def test_attribute_order_does_not_matter(self):
        html = """<link rel="stylesheet" href="a.css">
<link href='b.css' rel='stylesheet'>
<LINK href=c.css media="screen" REL=stylesheet>
<link rel="preload stylesheet" href="d.css" as="style">
<link rel="icon" href="favicon.css">
<link rel="stylesheet">"""
        self.assertEqual(judge_packet.stylesheet_hrefs(html), ["a.css", "b.css", "c.css", "d.css"])

    def test_href_first_css_reaches_the_packet(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "site.css").write_text("body{color:#A3A3A3}", encoding="utf-8")
            html = '<link href="site.css" rel="stylesheet">'
            self.assertIn("#A3A3A3", judge_packet.local_css(root / "index.html", html))


class GateNormalization(unittest.TestCase):
    def test_failures_with_pass_are_blocked(self):
        entry, notes = judge_pair.normalize_gate({"status": "pass", "floor_failures": ["contrast: 2.5:1"]})
        self.assertEqual(entry["status"], "blocked")
        self.assertTrue(notes)

    def test_unknown_or_missing_status_is_unverified(self):
        for raw in ({"status": "ok"}, {"status": ""}, {}, None, "pass"):
            entry, notes = judge_pair.normalize_gate(raw)
            self.assertEqual(entry["status"], "unverified", raw)
            self.assertTrue(notes, raw)

    def test_clean_values_pass_through(self):
        for status in judge_pair.GATE_STATUSES:
            failures = ["x"] if status == "blocked" else []
            entry, notes = judge_pair.normalize_gate({"status": status.upper(), "floor_failures": failures})
            self.assertEqual(entry["status"], status)
            self.assertEqual(notes, [])

    def test_contradictory_judge_cannot_pass_a_side(self):
        key = {"a": "a", "b": "b", "orders": {"r1": "AB", "r2": "BA"}, "image_counts": {}}
        bad = {"status": "pass", "floor_failures": ["contrast: body text 2.5:1"]}
        good = {"status": "pass", "floor_failures": []}
        outputs = {
            "r1": {"preferred": "first", "ship_gate": {"first": good, "second": bad}},
            "r2": {"preferred": "second", "ship_gate": {"first": bad, "second": {"status": "maybe"}}},
        }
        result = judge_pair.resolve(key, outputs)
        self.assertEqual(result["ship_gate"]["B"]["status"], "blocked")
        self.assertEqual(result["ship_gate"]["A"]["status"], "unverified")
        self.assertTrue(any("contradicts" in w for w in result["warnings"]))


if __name__ == "__main__":
    unittest.main()
