"""Run each density/mode in a fresh process for peak RSS."""
import argparse
import json
import resource
import time

import numpy as np
from check import FRAME
from solver import MODES, solve


def measure(mode, size, hard, repeats):
    x = np.repeat(FRAME, size, axis=1)
    x[-1, hard:, 0] = -8/128
    elapsed = []
    for run in range(repeats+1):
        log = {}
        start = time.perf_counter_ns()
        try:
            solve(x, mode, records=log)
        except ArithmeticError:
            if not any("error" in r for r in log.get("pending", {}).values()):
                raise
        duration = (time.perf_counter_ns()-start)/1e6
        if run:
            elapsed.append(duration)
        rows = list(log["pending"].values())
        if len(rows) != hard:
            raise RuntimeError("unexpected fixture classification")
        summary = dict(work=log["work"], rescued=sum("proof" in r for r in rows),
                       rejected=sum("error" in r for r in rows),
                       errors=sorted({r["error"] for r in rows if "error" in r}),
                       **{key: sum(r[key] for r in rows)
                          for key in ("steps", "evals", "gradient")})
        if run and summary != previous:
            raise RuntimeError("unstable outcome")
        previous = summary
        del rows, log
    times = np.percentile(elapsed, [50, 95, 100]).tolist()
    print(json.dumps(dict(mode=mode, frames=size, pending=hard, **summary,
                          block_ms=times, repeats=repeats,
                          ms_per_rescue=times[0]/summary["rescued"] if summary["rescued"] else None,
                          rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=MODES)
    parser.add_argument("hard", type=int)
    parser.add_argument("--size", type=int, default=16)
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    if not 0 <= args.hard <= args.size or min(args.size, args.repeats) < 1:
        parser.error("invalid counts")
    measure(args.mode, args.size, args.hard, args.repeats)
