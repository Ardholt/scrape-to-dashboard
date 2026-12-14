import csv
import tempfile
import unittest
from pathlib import Path

from scrapedash.clean import clean_record, dedupe, norm_name
from scrapedash.parsers import SITES, parse_buildregister, parse_localpros, parse_tradeboard
from scrapedash.pipeline import file_fetcher, run_once
from scrapedash.schedule import run_forever

FIX = Path(__file__).resolve().parent.parent / "fixtures"


def page(site, n=1):
    return (FIX / site / f"page{n}.html").read_text()


class Parsers(unittest.TestCase):
    def test_each_layout_yields_rows_with_all_fields(self):
        for site, fn in [("tradeboard", parse_tradeboard), ("buildregister", parse_buildregister), ("localpros", parse_localpros)]:
            rows = fn(page(site))
            self.assertGreaterEqual(len(rows), 5, site)
            for r in rows:
                for f in ("name", "city", "trade", "team", "rating"):
                    self.assertIn(f, r, f"{site} {r}")

    def test_header_row_not_parsed_as_firm(self):
        names = [r["name"] for r in parse_tradeboard(page("tradeboard"))]
        self.assertNotIn("Name", names)


class Clean(unittest.TestCase):
    def test_name_variants_collapse(self):
        a = norm_name("HARBOUR JOINERY")
        for v in ("Harbour Joinery Ltd", "harbour  joinery ", "Harbour Joinery"):
            self.assertEqual(norm_name(v), a)
        self.assertEqual(norm_name("Alder & Pine Carpentry"), norm_name("Alder and Pine Carpentry"))

    def test_bad_values_become_none(self):
        r = clean_record({"name": "X Works", "team": "n/a", "rating": "9.5/5", "city": " corvale "}, "s")
        self.assertIsNone(r["team"])
        self.assertIsNone(r["rating"])
        self.assertEqual(r["city"], "Corvale")

    def test_empty_name_dropped(self):
        self.assertIsNone(clean_record({"name": "  "}, "s"))

    def test_dedupe_priority_and_gap_fill(self):
        a = clean_record({"name": "Foo Ltd", "city": "", "trade": "Tiling", "team": "5", "rating": "4"}, "b")
        b = clean_record({"name": "FOO", "city": "Dunmere", "trade": "Roofing", "team": "9", "rating": "3"}, "a")
        rows, st = dedupe([a, b], {"a": 1, "b": 2})
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["trade"], "Roofing")  # site a wins
        self.assertEqual(rows[0]["city"], "Dunmere")
        self.assertEqual(rows[0]["sources"], "a|b")
        self.assertEqual(st["duplicates_removed"], 1)


class Pipeline(unittest.TestCase):
    def test_full_run_outputs(self):
        with tempfile.TemporaryDirectory() as d:
            rows, log = run_once(file_fetcher(FIX), d, now="T0")
            self.assertEqual(log["status"], "ok")
            self.assertTrue((Path(d) / "dashboard.xlsx").exists())
            with open(Path(d) / "cleaned.csv") as f:
                got = list(csv.DictReader(f))
            self.assertEqual(len(got), len(rows))
            names = [r["name"] for r in got]
            self.assertEqual(len(names), len(set(n.lower() for n in names)))
            self.assertGreater(log["dedupe"]["duplicates_removed"], 0)
            self.assertLess(log["dedupe"]["out"], log["dedupe"]["in"])

    def test_run_is_deterministic(self):
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            run_once(file_fetcher(FIX), d1, write_xlsx=False)
            run_once(file_fetcher(FIX), d2, write_xlsx=False)
            self.assertEqual((Path(d1) / "cleaned.csv").read_text(), (Path(d2) / "cleaned.csv").read_text())

    def test_one_site_failing_gives_partial(self):
        base = file_fetcher(FIX)

        def flaky(site):
            if site == "localpros":
                raise TimeoutError("down")
            return base(site)

        with tempfile.TemporaryDirectory() as d:
            rows, log = run_once(flaky, d, write_xlsx=False)
            self.assertEqual(log["status"], "partial")
            self.assertEqual(log["errors"][0]["site"], "localpros")
            self.assertGreater(len(rows), 0)

    def test_workbook_has_formulas_and_sheets(self):
        from openpyxl import load_workbook
        with tempfile.TemporaryDirectory() as d:
            run_once(file_fetcher(FIX), d)
            wb = load_workbook(Path(d) / "dashboard.xlsx")
            self.assertEqual(wb.sheetnames, ["Summary", "Data", "Run log"])
            self.assertTrue(str(wb["Summary"]["B3"].value).startswith("=COUNTA"))


class Schedule(unittest.TestCase):
    def test_runs_n_times_with_start_to_start_spacing(self):
        t = [0.0]
        sleeps = []
        calls = []

        def clock():
            return t[0]

        def sleep(s):
            sleeps.append(s)
            t[0] += s

        def job():
            calls.append(1)
            t[0] += 2  # job takes 2s

        self.assertEqual(run_forever(job, 10, max_runs=3, sleep=sleep, clock=clock), 3)
        self.assertEqual(sleeps, [8, 8])

    def test_job_error_does_not_stop_loop(self):
        n = []

        def job():
            n.append(1)
            raise RuntimeError("x")

        self.assertEqual(run_forever(job, 0, max_runs=2, sleep=lambda s: None), 2)


if __name__ == "__main__":
    unittest.main()
