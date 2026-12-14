"""Run one scrape cycle across all sites; write CSV, run log, XLSX."""
import csv
import json
import time
from pathlib import Path

from .clean import clean_record, dedupe
from .parsers import SITES

FIELDS = ["name", "city", "trade", "team", "rating", "sources", "seen"]


def file_fetcher(root):
    """Fetcher reading pages from root/<site>/pageN.html (offline runs, tests)."""
    root = Path(root)

    def fetch(site):
        pages = sorted((root / site).glob("page*.html"))
        return [p.read_text(encoding="utf-8") for p in pages]

    return fetch


def http_fetcher(base_urls, timeout=15, delay=1.0):
    """Polite live fetcher: one request per page, fixed delay, no retries storm.
    base_urls: {site: [url, ...]} supplied by the operator's own config."""
    import urllib.request

    def fetch(site):
        out = []
        for url in base_urls[site]:
            req = urllib.request.Request(url, headers={"User-Agent": "scrapedash/1.0"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                out.append(r.read().decode("utf-8", "replace"))
            time.sleep(delay)
        return out

    return fetch


def run_once(fetch, outdir, now=None, write_xlsx=True):
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    started = now or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    log = {"started": started, "sites": {}, "errors": []}
    cleaned = []
    for site, cfg in SITES.items():
        try:
            pages = fetch(site)
            raws = [r for html in pages for r in cfg["parser"](html)]
            good = [c for c in (clean_record(r, site) for r in raws) if c]
            cleaned += good
            log["sites"][site] = {"pages": len(pages), "parsed": len(raws), "kept": len(good), "dropped": len(raws) - len(good)}
        except Exception as e:  # one site failing must not stop the others
            log["errors"].append({"site": site, "error": type(e).__name__ + ": " + str(e)})
            log["sites"][site] = {"pages": 0, "parsed": 0, "kept": 0, "dropped": 0}
    prio = {s: c["priority"] for s, c in SITES.items()}
    rows, stats = dedupe(cleaned, prio)
    log["dedupe"] = stats
    log["status"] = "ok" if not log["errors"] else "partial"
    csv_path = outdir / "cleaned.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    with (outdir / "run_log.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(log, sort_keys=True) + "\n")
    if write_xlsx:
        from .dashboard import build_workbook
        build_workbook(rows, log, outdir / "dashboard.xlsx")
    return rows, log
