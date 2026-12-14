import argparse
from .pipeline import file_fetcher, run_once
from .schedule import run_forever


def main():
    p = argparse.ArgumentParser(prog="scrapedash")
    p.add_argument("--pages", required=True, help="folder holding <site>/pageN.html")
    p.add_argument("--out", default="out", help="output folder")
    p.add_argument("--every", type=int, default=0, help="repeat every N seconds (0 = once)")
    p.add_argument("--runs", type=int, default=None, help="stop after N runs")
    a = p.parse_args()
    job = lambda: print(run_once(file_fetcher(a.pages), a.out)[1]["dedupe"])
    if a.every:
        run_forever(job, a.every, a.runs)
    else:
        job()


if __name__ == "__main__":
    main()
