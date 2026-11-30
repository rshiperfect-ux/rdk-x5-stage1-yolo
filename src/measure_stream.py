#!/usr/bin/env python3
"""Measure real JPEG delivery, rather than trusting advertised camera FPS."""
import argparse
import json
import time
import urllib.request


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8080/stream.mjpg")
    parser.add_argument("--seconds", type=float, default=20.)
    args = parser.parse_args()
    times, buffer = [], bytearray()
    begin = time.monotonic()
    with urllib.request.urlopen(args.url, timeout=5) as response:
        while time.monotonic() - begin < args.seconds:
            chunk = response.read1(65536)
            if not chunk:
                raise RuntimeError("Stream ended")
            buffer.extend(chunk)
            while True:
                start = buffer.find(b"\xff\xd8")
                end = buffer.find(b"\xff\xd9", max(0, start))
                if start < 0 or end < 0:
                    break
                times.append(time.monotonic())
                del buffer[:end + 2]
            if len(buffer) > 2 * 1024 * 1024:
                raise RuntimeError("Oversized frame")
    elapsed = times[-1] - times[0] if len(times) > 1 else 0.
    print(json.dumps(dict(frames=len(times), frame_span_seconds=elapsed,
                          measured_fps=(len(times)-1)/elapsed if elapsed else 0.)), flush=True)


if __name__ == "__main__":
    main()
