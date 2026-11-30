#!/usr/bin/env python3
"""Record operator-assisted zone trials without saving camera images or audio.

Markers record instructions/confirmations, not exact physical movement times.
The raw ROS observations and alerts must be reviewed against those markers;
this collector does not count model observations as ground-truth success.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import signal
import time


def stamp():
    return dict(received_monotonic=time.monotonic(),
                received_utc=datetime.now(timezone.utc).isoformat())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    parser.add_argument("--seconds", type=float, default=1800.)
    parser.add_argument("--planned-trials", type=int, default=10)
    parser.add_argument("--mark", choices=("remove_instruction", "removed_confirmed",
                                          "place_instruction", "placed_confirmed",
                                          "trial_end", "session_end"))
    parser.add_argument("--trial", type=int)
    args = parser.parse_args()
    if not 1 <= args.planned_trials <= 20:
        parser.error("Planned trials must be 1..20")
    output = Path(args.output)
    if args.mark:
        if not output.is_dir() or (args.mark != "session_end" and
                                   (args.trial is None or not 1 <= args.trial <= args.planned_trials)):
            parser.error("A marker needs an existing run directory and a valid trial number")
        event = dict(kind=args.mark, trial=args.trial, **stamp())
        with (output / "markers.jsonl").open("a") as handle:
            handle.write(json.dumps(event) + "\n")
        print(json.dumps(event), flush=True)
        return
    if not 5 <= args.seconds <= 3600:
        parser.error("Duration must be 5..3600 seconds")
    output.mkdir(parents=True, exist_ok=False)
    import rclpy
    from std_msgs.msg import String

    started = stamp()
    (output / "run.json").write_text(json.dumps(dict(
        **started, max_seconds=args.seconds, planned_trials=args.planned_trials,
        recording="ROS metadata and operator markers only; no images/video/audio",
        timing_scope="ROS source/receipt timestamps; operator markers are not physical onset timestamps"
    ), indent=2))
    stopped = False
    def stop(_signum, _frame):
        nonlocal stopped
        stopped = True
    rclpy.init()
    node = rclpy.create_node("guardian_trial_recorder")
    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    count, events, last_state, last_flush = 0, 0, None, time.monotonic()
    with (output / "tracks.jsonl").open("x") as tracks_file, \
            (output / "alerts.jsonl").open("x") as alerts_file:
        def tracks(msg):
            nonlocal count, last_state, last_flush
            value = json.loads(msg.data)
            row = {key: value.get(key) for key in (
                "frame", "source_stamp_ns", "zone_state", "alert_count", "tracks")}
            row.update(stamp())
            tracks_file.write(json.dumps(row) + "\n")
            count += 1
            state = (row["zone_state"], row["alert_count"])
            if state != last_state:
                print(json.dumps(dict(kind="state", **row)), flush=True)
                last_state = state
                tracks_file.flush()
            if time.monotonic() - last_flush >= 1:
                tracks_file.flush()
                last_flush = time.monotonic()

        def alert(msg):
            nonlocal events
            row = dict(**json.loads(msg.data), **stamp())
            alerts_file.write(json.dumps(row) + "\n")
            alerts_file.flush()
            events += 1
            print(json.dumps(dict(kind="alert", **row)), flush=True)

        subscriptions = [node.create_subscription(String, "/guardian/tracks", tracks, 1),
                         node.create_subscription(String, "/guardian/alerts", alert, 10)]
        print("RECORDER_READY " + str(output), flush=True)
        reason = "duration_limit"
        try:
            while not stopped and time.monotonic() - started["received_monotonic"] < args.seconds:
                rclpy.spin_once(node, timeout_sec=.25)
            if stopped:
                reason = "operator_stop"
        finally:
            ended = stamp()
            node.destroy_node()
            rclpy.shutdown()
            (output / "summary.json").write_text(json.dumps(dict(
                started=started, ended=ended,
                duration_seconds=ended["received_monotonic"] - started["received_monotonic"],
                track_messages=count, alert_events=events, reason=reason,
                result="Raw observations only; review against operator markers before scoring trials."
            ), indent=2))


if __name__ == "__main__":
    main()
