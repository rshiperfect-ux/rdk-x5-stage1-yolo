#!/usr/bin/env python3
"""Collect a bounded live run with exact per-output-frame latency samples."""
import argparse
import csv
import io
import json
from pathlib import Path
import statistics
import time
import urllib.request


def read(url):
    with urllib.request.urlopen(url, timeout=5) as response:
        return response.read().decode()


def percentile(values, fraction):
    ordered = sorted(values)
    index = (len(ordered)-1) * fraction
    low = int(index)
    high = min(low+1, len(ordered)-1)
    return ordered[low] + (ordered[high]-ordered[low]) * (index-low)


def distribution(values):
    return dict(min=min(values), mean=statistics.mean(values), median=statistics.median(values),
                p95=percentile(values, .95), max=max(values))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8081")
    parser.add_argument("--seconds", type=float, default=45.)
    parser.add_argument("--output", required=True, help="New output directory (must not exist)")
    args = parser.parse_args()
    if not 5 <= args.seconds <= 1800:
        parser.error("Run duration must be 5..1800 seconds")
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=False)
    initial = json.loads(read(args.url + "/status.json"))
    start = initial["server_monotonic"]
    statuses = [initial]
    begin = time.monotonic()
    while time.monotonic()-begin < args.seconds:
        time.sleep(max(0., min(1., args.seconds - (time.monotonic()-begin))))
        statuses.append(json.loads(read(args.url + "/status.json")))
    end = statuses[-1]["server_monotonic"]
    rows = [r for r in csv.DictReader(io.StringIO(read(args.url + "/metrics.csv")))
            if start <= float(r["completed_monotonic"]) <= end]
    if len(rows) < 2:
        raise RuntimeError("Insufficient fresh frames for benchmark")
    times = [float(r["completed_monotonic"]) for r in rows]
    summary = dict(duration_seconds=end-start, frames=len(rows),
                   measured_output_fps=(len(rows)-1)/(times[-1]-times[0]),
                   bpu_forward_ms=distribution([float(r["inference_ms"]) for r in rows]),
                   ros_ingress_to_encoded_output_ms=distribution([float(r["processing_ms"]) for r in rows]),
                   status_samples=len(statuses), stale_samples=sum(s["status"] != "LIVE" for s in statuses),
                   alerts_before=initial["alert_count"], alerts_after=statuses[-1]["alert_count"],
                   measurement_scope="JPEG receipt at ROS camera node to encoded viewer output; excludes sensor/raw-capture/browser")
    with (output / "frames.csv").open("x", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (output / "statuses.json").write_text(json.dumps(statuses, indent=2))
    (output / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    main()
