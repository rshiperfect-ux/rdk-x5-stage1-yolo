#!/usr/bin/env python3
"""Observe a user-performed USB camera unplug/replug; never stop the camera.

Records device presence and HTTP status only, without images, video or audio.
Device reappearance is polled: recovery timing is not an electrical USB timestamp.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import signal
import time
import urllib.request


def read_status(base):
    try:
        with urllib.request.urlopen(base.rstrip("/") + "/status.json", timeout=1) as response:
            return json.load(response)
    except Exception as exc:
        return {"observation_error": str(exc)}


def evaluate(samples):
    """Require actual device absence, an outage, and three advancing fresh results."""
    if not samples:
        return {"passed": False, "reason": "No samples"}
    initial = samples[0]
    start_frames = initial.get("viewer", {}).get("frames", 0)
    start_sequence = initial.get("raw", {}).get("sequence", 0)
    start_reopens = initial.get("raw", {}).get("reopens", 0)
    disconnected, reconnected, recovered = None, None, None
    stale = False
    last_frames, last_sequence, streak = start_frames, start_sequence, 0
    for sample in samples[1:]:
        raw, viewer = sample.get("raw", {}), sample.get("viewer", {})
        if not sample["device_present"]:
            if disconnected is None:
                disconnected = sample["elapsed"]
            # A second disconnect invalidates a partially observed recovery.
            reconnected, recovered, streak = None, None, 0
        if disconnected is not None and viewer.get("status") == "STALE":
            stale = True
        if disconnected is not None and sample["device_present"] and reconnected is None:
            reconnected = sample["elapsed"]
            last_frames = viewer.get("frames", 0)
            last_sequence = raw.get("sequence", 0)
        fresh = (reconnected is not None and stale and not raw.get("error") and
                 not raw.get("observation_error") and viewer.get("status") == "LIVE" and
                 not viewer.get("error") and raw.get("age_seconds") is not None and
                 raw["age_seconds"] < 1 and viewer.get("frame_age_seconds", 999) < 1 and
                 raw.get("reopens", 0) > start_reopens and
                 raw.get("sequence", 0) > max(last_sequence, start_sequence) and
                 viewer.get("frames", 0) > max(last_frames, start_frames))
        streak = streak + 1 if fresh else 0
        if reconnected is not None:
            last_frames = viewer.get("frames", last_frames)
            last_sequence = raw.get("sequence", last_sequence)
        if streak >= 3:
            recovered = sample["elapsed"]
            break
    passed = disconnected is not None and reconnected is not None and stale and recovered is not None
    return dict(passed=passed, device_absence_observed=disconnected is not None,
                stale_observed=stale, disconnect_elapsed=disconnected,
                device_return_elapsed=reconnected, recovery_elapsed=recovered,
                recovery_from_observed_device_return_seconds=(
                    recovered - reconnected if recovered is not None else None),
                criterion="Device absent, viewer STALE, device returns, raw reopen, three advancing fresh outputs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", default="http://127.0.0.1:8080")
    parser.add_argument("--viewer", default="http://127.0.0.1:8081")
    parser.add_argument("--device", default="/dev/video0")
    parser.add_argument("--output", required=True, help="New output directory")
    parser.add_argument("--seconds", type=float, default=300)
    args = parser.parse_args()
    if not 10 <= args.seconds <= 1800:
        parser.error("Observation duration must be 10..1800 seconds")
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=False)
    stopped = False
    def stop(_signal, _frame):
        nonlocal stopped
        stopped = True
    for signum in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(signum, stop)
    begin = time.monotonic()
    samples, last_state = [], None
    with (output / "samples.jsonl").open("x") as handle:
        try:
            while not stopped and time.monotonic() - begin < args.seconds:
                present = Path(args.device).exists()
                raw, viewer = read_status(args.raw), read_status(args.viewer)
                sample = dict(elapsed=time.monotonic() - begin,
                              observed_utc=datetime.now(timezone.utc).isoformat(),
                              device_present=present, raw=raw, viewer=viewer)
                samples.append(sample)
                handle.write(json.dumps(sample) + "\n")
                handle.flush()
                state = (present, raw.get("error"), viewer.get("status"))
                if state != last_state:
                    print(json.dumps(dict(kind="state", **sample)), flush=True)
                    last_state = state
                if len(samples) == 1:
                    if not present or viewer.get("status") != "LIVE" or raw.get("error"):
                        raise RuntimeError("Start only with a present camera and a live pipeline")
                    print("READY_FOR_PHYSICAL_UNPLUG", flush=True)
                if evaluate(samples)["passed"]:
                    break
                time.sleep(.25)
        finally:
            report = dict(test="Observed physical USB device removal/reappearance",
                          duration_seconds=time.monotonic() - begin,
                          recording="Device presence and HTTP status metadata only",
                          timing_limit="Polling and sequential HTTP reads; not exact physical/electrical onset",
                          **evaluate(samples))
            (output / "summary.json").write_text(json.dumps(report, indent=2))
            print(json.dumps(report), flush=True)


if __name__ == "__main__":
    main()
