"""Summarize the access log of the portal: response times by public route and in the first minute of each hour.

    docker compose logs --no-log-prefix --since 24h portal | python scripts/latency_report.py

The log has no addresses, browsers or query strings (see `portal` in compose.yaml). The times do not include
the wait for a free worker: if requests queue, look also at the share of time that the workers are busy."""

import re
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from math import ceil

LINE = re.compile(r"\[(\S+ [+-]\d{4})\] [A-Z]+ (\S+) (\d{3}) \S+ (\d+)$")
WORKERS = 2  # --workers in compose.yaml
WEBSITE_LIMIT = 5  # seconds that the website waits for this API


def percentile(values, share):
    return sorted(values)[ceil(len(values) * share) - 1]


def report(lines) -> str:
    routes, groups, times, busy, failed, killed = defaultdict(list), defaultdict(list), [], 0, 0, 0
    for line in lines:
        killed += "WORKER TIMEOUT" in line
        match = LINE.search(line.strip())
        if not match:
            continue
        seconds = int(match[4]) / 1e6
        # The log has the moment when the answer ended.
        moment = datetime.strptime(match[1], "%d/%b/%Y:%H:%M:%S %z") - timedelta(seconds=seconds)
        times.append(moment)
        busy += seconds
        if not match[2].startswith("/api/public/"):
            continue
        routes[re.sub(r"/\d+(?=/)", "/<n>", match[2])].append(seconds)
        groups["first minute of each hour" if moment.minute == 0 else "rest of the hour"].append(seconds)
        failed += match[3][0] == "5"
    if not routes:
        return "No public requests in the log."

    def row(name, values):
        slow = sum(value >= WEBSITE_LIMIT for value in values) / len(values)
        return (f"| {name} | {len(values)} | {percentile(values, .5) * 1000:.0f} | {percentile(values, .95) * 1000:.0f} "
                f"| {max(values) * 1000:.0f} | {slow:.2%} |")

    span = max((max(times) - min(times)).total_seconds(), 1)
    everything = [value for values in routes.values() for value in values]
    return "\n".join([
        f"| Route | Requests | p50 ms | p95 ms | Max ms | {WEBSITE_LIMIT} s or more |", "| --- | --: | --: | --: | --: | --: |",
        row("all", everything), *(row(name, groups[name]) for name in sorted(groups)),
        *(row(f"`{name}`", routes[name]) for name in sorted(routes, key=lambda name: -sum(routes[name]))), "",
        f"5xx answers: {failed}. Workers killed by timeout: {killed}. Workers busy {busy / span / WORKERS:.1%} of the time."])


if __name__ == "__main__":
    print(report(sys.stdin))
