# RDK X5 ROS 2 performance and stream recovery

Publication scope: this public edition includes reports, summary tables and eight approved scene stills. Raw CSV/JSON/JSONL, per-frame tracks, timestamps, system/IP logs and development screenshots remain private. Raw filenames mentioned below describe the locally retained experiment records; linked run directories contain public summary pages.

These are short, sequential measurements on the participant's RDK X5 with the same 640x480 USB camera scene. They are not a 30-minute soak test, a detection-accuracy evaluation, or proof of complete Stage 3 eligibility.

## Measured comparison

| Configuration | Run | Output frames | Measured output FPS | BPU mean / p95 (ms) | ROS pipeline mean / p95 (ms) | Sampled STALE statuses | Alerts before → after |
|---|---:|---:|---:|---:|---:|---:|---|
| Requested 15 FPS, automatic exposure | 30.00 s | 225 | 7.501 | 24.30 / 28.60 | 110.20 / 119.97 | 0 of 31 | 1 → 1 |
| Requested 30 FPS, automatic exposure | 45.01 s | 375 | 8.331 | 22.53 / 27.58 | 109.30 / 116.77 | 0 of 46 | 1 → 1 |
| Requested 30 FPS, fixed 30 ms exposure | 45.01 s | 675 | 15.004 | 20.02 / 20.35 | 94.12 / 96.57 | 0 of 46 | 1 → 1 |

Direct measurements of the raw MJPEG stream, before ROS/BPU processing, were 7.532 FPS over 152 frames in the original configuration; 8.347 FPS over 85 frames after requesting 30 FPS alone; and 15.106 FPS over 152 frames with fixed 30 ms exposure. This supports capture cadence as the original bottleneck. Changing exposure produced the largest observed improvement; it does not establish that neural-network execution itself became intrinsically faster.

The optimized short run meets the proposed 10 FPS minimum and approximately the 15 FPS stretch target. It doubles measured output rate relative to the initial run and reduces the measured p95 ROS pipeline latency from about 120 to 97 ms. Image brightness decreases with fixed exposure. The phone remained detectable in the observed scene, but no accuracy equivalence is claimed. More light may be needed in a darker room.

## Completed 30-minute stationary-phone run — 2026-11-30

After adjusting the camera scene, a short diagnostic sample detected the phone in 120 of 120 ROS detection messages (scores 0.541–0.808). This was a setup check, not an accuracy evaluation. The earlier angle produced only one phone detection in a 20-frame sample; its interrupted run is not counted as a completed soak test.

The final fixed-angle run lasted **1800.006 seconds**, from approximately **15:51:12 to 16:21:12 Asia/Bangkok**. It used the existing 640x480 MJPEG capture, requested 30 FPS, fixed 30 ms exposure, YOLOv5s BPU detector, and four ROS 2 nodes. This is a different scene/session from the short comparison above.

| Measurement | Result |
|---|---:|
| Encoded output frames | 27,014 |
| Measured output FPS | 15.007 |
| BPU forward mean / p95 | 18.97 / 20.03 ms |
| ROS-ingress-to-encoded-output mean / p95 | 115.55 / 119.79 ms |
| Largest gap between consecutive encoded outputs | 114.02 ms |
| LIVE status samples | 1,791 / 1,791 |
| Status samples reporting a phone | 1,791 / 1,791 |
| Sampled track ID | 18 throughout |
| Cumulative alert count, start → end | 2 → 2 |
| Highest sampled temperature across the two thermal zones | 73.58 °C |

The alert had already latched before the run. The cumulative count includes setup activity; **no additional alert occurred during this stationary-phone run**. No gaps over one second appeared in the per-output timing rows. Status was sampled approximately once per second; these observations do not establish per-frame detection accuracy, empty-zone false-positive rate, hardware reconnect behavior, or full Stage 3 eligibility. Temperature samples alone do not establish whether clock throttling occurred.

The [public run summary and approved stills](../evidence/ros2_benchmarks/stage3_stable_angle_20261130_165111/) accompany the table above. Per-frame CSVs, status samples, resource logs and setup observations remain private. Local verification confirmed the saved CSV/status counts matched the run summary. No video or audio was recorded.

## Metric boundaries

Output FPS is `(number of output samples - 1) / elapsed time between first and last output sample`. Timing distributions use one sample per encoded viewer output, not sparse status polls. p95 uses linear interpolation on sorted samples. BPU time covers the forward pass only.

ROS pipeline time starts when the camera node receives a complete JPEG from the raw HTTP capture service and ends after the viewer encodes the annotated output. It includes ROS transport, inference, tracking/rules, and viewer work. It **excludes** camera exposure, capture-service encoding before ROS ingress, display-network delay, and browser rendering. These values must not be described as full sensor-to-screen latency.

Status is sampled once per second, so zero sampled STALE states does not prove that no sub-second interruption occurred. Raw per-frame CSVs and status samples are retained under `evidence/ros2_benchmarks/`.

## Reproduce the optimized capture

On the board, with no competing owner of the USB camera:

```bash
cd /home/sunrise/edge_guardian_ros
python3 src/camera_preview.py --bind 192.0.2.10 --port 8080 \
  --fps 30 --exposure-ms 30
```

The exposure flag applies V4L2 manual exposure and an absolute value of 300. The [Linux camera-control reference](https://www.kernel.org/doc/html/v6.19-rc2/userspace-api/media/v4l/ext-ctrls-camera.html) defines absolute exposure units as 100 microseconds. The flag is optional; omitting it preserves camera exposure settings. To explicitly restore this webcam's original aperture-priority auto exposure:

```bash
v4l2-ctl -d /dev/video0 --set-ctrl=auto_exposure=3
```

Start the ROS graph as documented in `ros2-prototype.md`. Then collect a new run (choose an output directory that does not already exist):

```bash
python3 src/measure_stream.py --url "http://$BOARD_IP:8080/stream.mjpg" --seconds 20
python3 src/benchmark_live.py --url "http://$BOARD_IP:8081" --seconds 45 --output evidence/new_benchmark_run
```

The viewer holds at most 36,000 timing rows in memory and exports them from `/metrics.csv`; no video is recorded. The benchmark tool selects only rows within its server-timestamp window, then writes `frames.csv`, `statuses.json`, and `summary.json`.

## Simulated stream-outage result

The recovery tool validated the capture PID, exact project script path, and process owner before pausing it. It paused raw capture for 7.087 seconds with SIGSTOP, then restored it using SIGCONT in a `finally` block. The ROS viewer reported STALE during the outage and recovered LIVE with advancing frames 1.290 seconds after resume.

This was a controlled process-pause test, **not a physical USB unplug/replug test**. It verifies source timeout/reconnection and pipeline recovery. Physical device recovery and power-loss recovery remain separate tests.

A browser inspection exposed another issue: when an MJPEG connection ended during an outage, the browser could retain its final old image even while the status text resumed. The viewer now holds the stream connection open without sending stale frames during an outage; the page also reconnects its image on a STALE-to-LIVE transition. A source frame number is drawn in the image so visual freshness can be checked independently of the status counter.

After that fix, the pause test was repeated against the configured capture script (`--fps 30 --exposure-ms 30`). The measured pause was 7.092 seconds and LIVE output recovered 1.283 seconds after resume. The already-open browser was observed STALE with watermark frame 1407, then returned to LIVE with watermark frame 1639 without a manual reload. Alerts stayed at 1 despite the changed track ID. The trace is `stream_pause_recovery_browser_fix.json`; screenshots are `evidence/stream_outage_stale.jpg` and `evidence/ros2_15fps_recovered.jpg`. This verifies automatic browser recovery in this one simulated outage, not all hardware-failure cases.

## Privately retained supporting records and remaining validation

- `evidence/ros2_benchmarks/benchmark_baseline_15_requested/`: 225 per-frame timing rows and summary.
- `evidence/ros2_benchmarks/benchmark_30_requested/`: 375 per-frame timing rows and summary.
- `evidence/ros2_benchmarks/benchmark_manual_30ms/`: 675 per-frame timing rows and summary.
- `evidence/ros2_benchmarks/stream_pause_recovery.json`: sampled outage/recovery trace.
- `evidence/ros2_benchmarks/exposure_auto.jpg` and `exposure_manual_30ms.jpg`: original, unmodified brightness comparison frames.

The rule and statistics suites passed 14 tests on the RDK X5. One 30-minute stationary-phone soak run is now complete as reported above. [Ten operator-assisted remove/place trials](zone-trials-2026-11-30.md) also passed in the fixed scene, each with a verified CLEAR state and exactly one new alert. A [ten-minute empty-zone observation](empty-zone-2026-11-30.md) then completed with no additional alerts across 9,005 encoded outputs. Four additional evidence-check tests verify that the physical-recovery observer cannot pass on a process pause, frozen LIVE counters, or stale advancing output. One [physical USB camera cycle](usb-recovery-2026-11-30.md) subsequently recovered automatically in 3.417 seconds after observed device reappearance, with no additional alert in the empty scene. [Buffer ownership was then corrected and revalidated](detector-memory-2026-11-30.md): identical results on the checked images, the then-complete 19-test suite passing, and a ten-minute patched live run with stable sampled detector RSS. Six audio/timing helper tests passed before microphone activation. A later [five-minute concurrent hardware test](sensor-timing-2026-11-30.md) measured 3,000 scalar audio/timing messages with 15.008 FPS vision and no STALE status; the microphone was then stopped. The [implementation status](implementation-status.md) reconciles actual interfaces and timing limits with the proposal. [Short-entry validation](brief-crossings-2026-11-30.md) subsequently recorded five qualifying appearances without an early alert across eight attempts; longer/boundary appearances remain in the evidence. Source, summarized evidence and the [Quick Start](quick-start.md) are included here; the [approved demonstration video](../media/README.md) is published and the final community/showcase submission links remain pending.
