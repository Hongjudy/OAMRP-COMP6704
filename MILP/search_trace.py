import csv
import math
from time import perf_counter

from docplex.mp.progress import ProgressClock, ProgressListener


def metric(value):
    # CPLEX represents an unavailable bound or gap with a very large sentinel.
    if value is not None and math.isfinite(value) and abs(value) < 1e19:
        return value
    return None


class SearchTrace(ProgressListener):
    """Record observations without requesting solutions or controlling branching."""
    def __init__(self, stream, start, interval):
        super().__init__(ProgressClock.All)
        self.start = start
        self.interval = interval
        self.stream = stream
        self.writer = csv.writer(stream)
        self.writer.writerow(["event", "elapsed_seconds", "incumbent", "best_bound",
                              "relative_gap", "processed_nodes", "remaining_nodes"])
        self.last_time = -math.inf
        self.best = None
        self.times = dict(first_feasible_seconds=None, first_gap_5pct_seconds=None,
                          first_gap_1pct_seconds=None)

    def record(self, event, incumbent=None, bound=None, gap=None, nodes=None, remaining=None):
        elapsed = perf_counter() - self.start
        incumbent, bound, gap = map(metric, (incumbent, bound, gap))
        if incumbent is None:
            gap = None
        changed = incumbent is not None and (self.best is None or incumbent < self.best)
        if changed:
            self.best = incumbent
        for key, reached in [
            ("first_feasible_seconds", incumbent is not None),
            ("first_gap_5pct_seconds", gap is not None and gap <= .05),
            ("first_gap_1pct_seconds", gap is not None and gap <= .01),
        ]:
            if reached and self.times[key] is None:
                self.times[key] = elapsed
                changed = True
        if event != "progress" or changed or elapsed - self.last_time >= self.interval:
            self.writer.writerow([event, elapsed, incumbent, bound, gap, nodes, remaining])
            self.stream.flush()
            self.last_time = elapsed

    def notify_progress(self, data):
        self.record("progress", data.current_objective if data.has_incumbent else None,
                    data.best_bound, data.mip_gap, data.current_nb_nodes, data.remaining_nb_nodes)
