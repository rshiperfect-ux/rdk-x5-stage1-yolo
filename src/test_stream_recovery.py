#!/usr/bin/env python3
"""Simulate a seven-second raw-capture outage, always restoring the process.

This is a process-pause test, not a physical USB disconnect test.
Run only on the RDK board, against this project's explicitly validated process.
"""
import argparse
import json
import os
from pathlib import Path
import signal
import time
import urllib.request


def read_json(url):
    with urllib.request.urlopen(url, timeout=3) as response:
        return json.load(response)


def interrupted(signum, frame):
    raise KeyboardInterrupt(f"Signal {signum}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", default="http://127.0.0.1:8080")
    parser.add_argument("--viewer", default="http://127.0.0.1:8081")
    parser.add_argument("--output", required=True)
    parser.add_argument("--expected-script", default="/home/sunrise/edge_guardian_ros/src/camera_preview.py")
    args = parser.parse_args()
    destination = Path(args.output)
    if destination.exists():
        raise FileExistsError(destination)
    raw = read_json(args.raw + "/status.json")
    initial = read_json(args.viewer + "/status.json")
    pid = int(raw["pid"])
    proc = Path("/proc") / str(pid)
    command = proc.joinpath("cmdline").read_bytes().split(b"\0")
    if os.fsencode(args.expected_script) not in command or proc.stat().st_uid != os.getuid():
        raise RuntimeError("Refusing to pause an unrecognized process")
    if initial["status"] != "LIVE":
        raise RuntimeError("Start test only with a live pipeline")
    for signum in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(signum, interrupted)
    samples = []
    pause_started = time.monotonic()
    try:
        os.kill(pid, signal.SIGSTOP)
        for _ in range(14):
            time.sleep(.5)
            samples.append(dict(elapsed=time.monotonic()-pause_started,
                                **read_json(args.viewer + "/status.json")))
    finally:
        os.kill(pid, signal.SIGCONT)
    resumed = time.monotonic()
    recovered = None
    while time.monotonic()-resumed < 20:
        sample = read_json(args.viewer + "/status.json")
        samples.append(dict(elapsed=time.monotonic()-pause_started, **sample))
        if sample["status"] == "LIVE" and sample["frames"] > initial["frames"] + 2:
            recovered = time.monotonic()-resumed
            break
        time.sleep(.25)
    report = dict(test="7-second raw capture process pause; NOT physical USB disconnect",
                  capture_pid=pid, pause_seconds=resumed-pause_started,
                  stale_observed=any(s["status"] == "STALE" for s in samples),
                  recovery_from_resume_seconds=recovered,
                  recovered=recovered is not None, samples=samples)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("x") as handle:
        json.dump(report, handle, indent=2)
    print(json.dumps({k: v for k, v in report.items() if k != "samples"}), flush=True)
    if recovered is None or not report["stale_observed"]:
        raise RuntimeError("Recovery check did not meet expected state transitions")


if __name__ == "__main__":
    main()
