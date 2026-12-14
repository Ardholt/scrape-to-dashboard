"""Interval scheduling with no dependencies."""
import time


def next_run(last_start, interval_s):
    return last_start + interval_s


def run_forever(job, interval_s, max_runs=None, sleep=time.sleep, clock=time.time):
    """Call job() every interval_s seconds, measured start-to-start.
    max_runs bounds the loop (used by tests). Job errors are logged, not fatal."""
    runs = 0
    while max_runs is None or runs < max_runs:
        t0 = clock()
        try:
            job()
        except Exception as e:
            print("run failed:", type(e).__name__, e)
        runs += 1
        if max_runs is not None and runs >= max_runs:
            break
        sleep(max(0, next_run(t0, interval_s) - clock()))
    return runs
