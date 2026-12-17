"""Evaluate one release window of HTTP request logs. Python 3.10+."""
import argparse
import csv
import json
import math
import sys
from decimal import Decimal
from pathlib import Path


def evaluate(stream, target=99.9, limit=300, minimum=100):
    if not 0 < target <= 100 or not math.isfinite(limit) or limit < 0 or minimum < 1:
        raise ValueError("Invalid availability, latency or sample threshold")
    rows = csv.DictReader(stream, strict=True)
    if rows.fieldnames != ["status", "latency_ms"]:
        raise ValueError("Expected header status,latency_ms")
    times = []
    errors = 0
    for row in rows:
        try:
            status = int(row["status"])
            ms = float(row["latency_ms"])
            if None in row or not 200 <= status <= 599 or not math.isfinite(ms) or ms < 0:
                raise ValueError
        except (TypeError, ValueError):
            raise ValueError(f"Invalid request on line {rows.line_num}") from None
        times.append(ms)
        errors += status >= 500
    n = len(times)
    if n < minimum:
        raise ValueError(f"Need at least {minimum} requests, received {n}")
    # The nearest-rank percentile includes failed requests.
    times.sort()
    p95 = times[(95 * n + 99) // 100 - 1]
    allowed = int(n * (100 - Decimal(str(target))) / 100)
    failures = []
    if errors > allowed:
        failures.append("availability")
    if p95 > limit:
        failures.append("p95_latency")
    return dict(requests=n, server_errors=errors, availability_pct=100 * (n-errors) / n,
                p95_ms=p95, budget_remaining=allowed-errors, failed_checks=failures,
                decision="BLOCK" if failures else "PASS")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, help="CSV with status,latency_ms")
    parser.add_argument("--availability", type=float, default=99.9)
    parser.add_argument("--p95-ms", type=float, default=300)
    parser.add_argument("--minimum", type=int, default=100)
    args = parser.parse_args()
    try:
        with args.file.open(encoding="utf-8-sig", newline="") as stream:
            report = evaluate(stream, args.availability, args.p95_ms, args.minimum)
    except (OSError, ValueError, csv.Error) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return int(bool(report["failed_checks"]))


if __name__ == "__main__":
    sys.exit(main())
