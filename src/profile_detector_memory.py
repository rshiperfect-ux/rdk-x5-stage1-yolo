#!/usr/bin/env python3
"""Bounded, isolated static-image detector profiling on the RDK board.

Loads a selected detector implementation without changing the live ROS process.
Saves JSON/CSV diagnostics only. No new image, video or audio capture is made.
"""
import argparse
import csv
import gc
import hashlib
import importlib.util
import json
from pathlib import Path
import resource
import sys
import time


def rss_kib():
    for row in Path("/proc/self/status").read_text().splitlines():
        if row.startswith("VmRSS:"):
            return int(row.split()[1])
    raise RuntimeError("Linux process RSS is unavailable")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--detector", required=True)
    parser.add_argument("--input", required=True)
    parser.add_argument("--model", default="/app/pydev_demo/models/yolov5s_672x672_nv12.bin")
    parser.add_argument("--loops", type=int, default=1000)
    parser.add_argument("--max-rss-mib", type=float, default=700)
    parser.add_argument("--output", required=True, help="New directory")
    args = parser.parse_args()
    if not 10 <= args.loops <= 10000 or not 100 <= args.max_rss_mib <= 1500:
        parser.error("Use 10..10000 loops and 100..1500 MiB RSS limit")
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=False)
    import cv2
    spec = importlib.util.spec_from_file_location("profiled_detector", args.detector)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    frame = cv2.imread(args.input)
    if frame is None:
        raise RuntimeError("Cannot read the existing input image")
    detector = module.BpuDetector(args.model)
    gc.collect()
    before = rss_kib()
    rows, digests, reference = [], set(), None
    started = time.monotonic()
    reason = "completed"
    for index in range(1, args.loops + 1):
        detections, forward_ms = detector.detect(frame)
        canonical = json.dumps(detections, sort_keys=True, separators=(",", ":"))
        digests.add(hashlib.sha256(canonical.encode()).hexdigest())
        if reference is None:
            reference = detections
            (output / "reference_detections.json").write_text(json.dumps(reference, indent=2))
        if index == 1 or index % 25 == 0 or index == args.loops:
            current = rss_kib()
            row = dict(iteration=index, elapsed_seconds=time.monotonic()-started,
                       rss_kib=current, peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                       gc_gen0=gc.get_count()[0], gc_gen1=gc.get_count()[1], gc_gen2=gc.get_count()[2],
                       gc_tracked_objects=len(gc.get_objects()), forward_ms=forward_ms)
            rows.append(row)
            if index == 1 or index % 250 == 0 or current > args.max_rss_mib * 1024:
                print(json.dumps(row), flush=True)
            if current > args.max_rss_mib * 1024:
                reason = "rss_limit"
                break
    before_gc = rss_kib()
    reclaimed = gc.collect()
    after_gc = rss_kib()
    with (output / "samples.csv").open("x", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    report = dict(reason=reason, iterations=index, duration_seconds=time.monotonic()-started,
                  initial_rss_kib=before, pre_final_gc_rss_kib=before_gc,
                  post_final_gc_rss_kib=after_gc,
                  peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                  final_gc_reclaimed_objects=reclaimed, distinct_detection_digests=sorted(digests),
                  detector_sha256=hashlib.sha256(Path(args.detector).read_bytes()).hexdigest(),
                  input_sha256=hashlib.sha256(Path(args.input).read_bytes()).hexdigest(),
                  gc_thresholds=gc.get_threshold(), python=sys.version,
                  note="Isolated repeated existing image; separate from live-camera benchmark")
    (output / "summary.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report), flush=True)


if __name__ == "__main__":
    main()
