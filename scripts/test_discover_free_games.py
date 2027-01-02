#!/usr/bin/env python3
"""Regression tests for scripts/discover_free_games.py (stdlib unittest)."""
import importlib.util
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

_SPEC = importlib.util.spec_from_file_location(
    "discover_free_games", Path(__file__).with_name("discover_free_games.py"))
dfg = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(dfg)


class FreeWeekendTest(unittest.TestCase):
    def test_null_variants_are_not_free_weekend(self):
        # Embedded data on ordinary Steam store pages reports null.
        for page in (
            '&quot;free_weekend&quot;: null',
            '&quot;free_weekend&quot;:null',
            '"free_weekend": null',
            '"free_weekend" :  null ',
            '"free_weekend": null}',
        ):
            with self.subTest(page=page):
                self.assertFalse(dfg.steam_is_free_weekend(page))

    def test_active_weekend_evidence_matches(self):
        for page in (
            '&quot;free_weekend&quot;: {"active": true}',
            '"free_weekend": true',
            '"free_weekend": {}',
            '<div id="game_area_purchase"><h2>Free Weekend</h2></div>',
        ):
            with self.subTest(page=page):
                self.assertTrue(dfg.steam_is_free_weekend(page))


class MarkdownTest(unittest.TestCase):
    def test_escape_roundtrip_keeps_link_text_inside_link(self):
        header = ("| Game | Platform | Ends | Regular price | How to claim |\n"
                  "| --- | --- | --- | --- | --- |\n")
        for title in ("\\](http://evil.example)", "A | B [C] \\ D", "plain"):
            with self.subTest(title=title):
                line = dfg.row({
                    "title": title, "platform": "GOG", "ends": None,
                    "regular": None, "url": "https://example.com/a",
                    "claim": "c"})
                rows = dfg.parse_existing(header + line + "\n")
                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0]["title"], title)
                self.assertEqual(rows[0]["url"], "https://example.com/a")


class DeadlineTest(unittest.TestCase):
    def test_parse_ends_keeps_full_displayed_minute(self):
        dt = dfg.parse_ends("2027-01-02 11:00 ET")
        self.assertEqual(dt.strftime("%Y-%m-%d %H:%M:%S"),
                         "2027-01-02 11:00:59")

    def test_manual_epic_row_survives_empty_discovery(self):
        now = datetime.now(dfg.ET)
        future = (now + timedelta(days=2)).strftime("%Y-%m-%d %H:%M ET")
        text = (
            "# Free Games\n\nLast updated: 2020-01-01.\n\n"
            "| Game | Platform | Ends | Regular price | How to claim |\n"
            "| --- | --- | --- | --- | --- |\n"
            f"| Manual Epic Game | Epic Games Store | {future} | $9.99 "
            "| manual claim |\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "free-games.md"
            path.write_text(text, encoding="utf-8")
            dfg.merge_write(path, [], {dfg.EPIC_PLATFORM})
            out = path.read_text(encoding="utf-8")
        rows = dfg.parse_existing(out)
        manual = [r for r in rows if r["title"] == "Manual Epic Game"]
        self.assertEqual(len(manual), 1)
        self.assertEqual(manual[0]["platform"], dfg.EPIC_PLATFORM)
        self.assertEqual(manual[0]["ends"], future)
        self.assertEqual(manual[0]["claim"], "manual claim")


if __name__ == "__main__":
    unittest.main()
