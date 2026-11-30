#!/usr/bin/env python3
"""Collect bounded scalar ROS sensor metadata; never subscribe to raw PCM/images."""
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
    parser.add_argument('--output', required=True)
    parser.add_argument('--seconds', type=float, default=600.)
    parser.add_argument('--mark')
    args = parser.parse_args()
    output = Path(args.output)
    if args.mark:
        if not output.is_dir():
            parser.error('Marker requires an existing run directory')
        with (output / 'markers.jsonl').open('a') as handle:
            handle.write(json.dumps(dict(label=args.mark, **stamp())) + '\n')
        return
    if not 5 <= args.seconds <= 1800:
        parser.error('Duration must be 5..1800 seconds')
    output.mkdir(parents=True, exist_ok=False)
    import rclpy
    from std_msgs.msg import String
    rclpy.init()
    node = rclpy.create_node('guardian_sensor_metadata_recorder')
    stopped = False
    def stop(*_):
        nonlocal stopped
        stopped = True
    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    started = stamp()
    counts = dict(audio=0, timing=0, vision=0)
    # Explicit allowlists prevent accidental persistence of future image/audio fields.
    fields = {
        'audio': ('sequence', 'sample_rate', 'samples', 'block_seconds', 'block_end_receive_ns',
                  'estimated_block_start_ns', 'active', 'recording', 'timestamp_scope',
                  'rms', 'dbfs', 'dc_offset', 'peak', 'clipped_fraction'),
        'timing': ('audio_sequence', 'audio_block_end_receive_ns', 'rms', 'dbfs', 'active',
                   'recording', 'timestamp_scope', 'aligned', 'camera_stamp_ns', 'delta_ms'),
        'vision': ('status', 'frames', 'fps', 'inference_ms', 'processing_ms',
                   'zone_state', 'alert_count', 'frame_age_seconds')}
    topics = {'audio': '/guardian/audio/level', 'timing': '/guardian/sensor_timing',
              'vision': '/guardian/status'}
    with (output / 'metadata.jsonl').open('x') as handle:
        def callback(kind):
            def receive(msg):
                value = json.loads(msg.data)
                row = {key: value.get(key) for key in fields[kind]}
                handle.write(json.dumps(dict(kind=kind, **stamp(), **row)) + '\n')
                counts[kind] += 1
                if counts[kind] % 10 == 0:
                    handle.flush()
            return receive
        subscriptions = [node.create_subscription(String, topic, callback(kind), 10)
                         for kind, topic in topics.items()]
        print('RECORDER_READY ' + str(output), flush=True)
        try:
            while not stopped and time.monotonic()-started['received_monotonic'] < args.seconds:
                rclpy.spin_once(node, timeout_sec=.25)
        finally:
            ended = stamp()
            node.destroy_node()
            if rclpy.ok():
                rclpy.shutdown()
            (output / 'summary.json').write_text(json.dumps(dict(
                started=started, ended=ended, counts=counts,
                duration_seconds=ended['received_monotonic']-started['received_monotonic'],
                reason='operator_stop' if stopped else 'duration_limit',
                recording='scalar metadata only; no audio/image files',
                timing_scope='application receipt stamps; markers are not physical onset times'), indent=2))


if __name__ == '__main__':
    main()
