#!/usr/bin/env python3
"""Capture one original JPEG from the existing preview without reopening USB."""
import argparse
import time
import urllib.request
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    data = bytearray()
    deadline = time.monotonic() + 10
    with urllib.request.urlopen(args.url, timeout=5) as response:
        while time.monotonic() < deadline:
            chunk = response.read1(65536)
            if not chunk:
                break
            data.extend(chunk)
            start = data.find(b"\xff\xd8")
            end = data.find(b"\xff\xd9", max(start, 0))
            if start >= 0 and end > start:
                output = Path(args.output)
                output.parent.mkdir(parents=True, exist_ok=True)
                output.write_bytes(data[start:end + 2])
                print(f"Original preview frame saved: {output}")
                return
            if len(data) > 8 * 1024 * 1024:
                raise RuntimeError("No complete JPEG found within 8 MiB")
    raise RuntimeError("Preview did not deliver a complete frame in time")


if __name__ == "__main__":
    main()
