# First integrated ROS 2 prototype

Publication scope: this public edition includes reports, summary tables and eight approved scene stills. Raw CSV/JSON/JSONL, per-frame tracks, timestamps, system/IP logs and development screenshots remain private. Raw filenames mentioned below describe the locally retained experiment records; linked run directories contain public summary pages.

## Verified result

Four distinct ROS 2 Humble nodes ran on the RDK X5 and were enumerated by `ros2 node list`: `/guardian_camera`, `/guardian_detector`, `/guardian_tracker`, and `/guardian_viewer`. BPU runtime initialization occurred in the detector process; a real phone dwell alert occurred in the tracker process at approximately 2.125 seconds. The viewer displayed continuously annotated frames through the existing LAN page on port 8081.

A `/guardian/status` message received through the ROS CLI reported LIVE, 326 frames, approximately 7.51 FPS, BPU forward time 21.05 ms, and pipeline processing time 108.72 ms. `/diagnostics` reported the tracker LIVE at 356 frames. Later browser inspection showed LIVE at 555 frames, approximately 7.5 FPS, alert count 1, track ID 1, and a 113.9 ms processing sample. These are individual short-run observations, not averages or p95 benchmarks. The 11 core rule tests also passed on the board in 0.028 seconds before launch.

## Actual graph

```mermaid
flowchart LR
    UVC[USB camera] --> RAW[Raw HTTP capture service :8080]
    RAW --> CAMERA[guardian_camera]
    CAMERA -->|CompressedImage| DET[guardian_detector / BPU]
    DET -->|String JSON v1| TRACK[guardian_tracker / CPU]
    TRACK -->|String JSON v1| VIEW[guardian_viewer]
    TRACK -->|alert event| ALERT[/guardian/alerts]
    VIEW --> HTTP[LAN live view :8081]
    VIEW --> STATUS[/guardian/status]
```

Detection and tracking execute in distinct OS processes with ROS 2 transport between them; the viewer and camera ingestion also have their own processes. This is a pipelined concurrent implementation, unlike the earlier sequential worker. It does not by itself establish resource utilization or speedup.

## Topic contracts

| Topic | Actual message type | Publisher → subscriber | Payload / rate |
|---|---|---|---|
| `/guardian/camera/compressed` | `sensor_msgs/msg/CompressedImage` | camera → detector | JPEG, ROS receipt timestamp, optical frame ID; observed pipeline about 7.5 Hz |
| `/guardian/detections` | `std_msgs/msg/String` | detector → tracker | JSON v1: frame, source_stamp_ns, width/height, detections, inference_ms, original JPEG as base64 |
| `/guardian/tracks` | `std_msgs/msg/String` | tracker → viewer | JSON v1: source metadata/JPEG, tracks, zone, zone_state, alert_count, last_alert |
| `/guardian/alerts` | `std_msgs/msg/String` | tracker → consumers | JSON v1 event: source stamp, number, track ID, class, dwell duration; event-driven |
| `/guardian/status` | `std_msgs/msg/String` | viewer → consumers | JSON status: LIVE/STALE, counters, FPS, timing, classes, IDs, zone state; 1 Hz |
| `/diagnostics` | `diagnostic_msgs/msg/DiagnosticArray` | each node → consumers | Node role, frame count, age, LIVE/WARN; 1 Hz per node |

Image transport uses the installed sensor-data QoS profile at both ends. JSON pipeline topics use reliable keep-last queues of depth 1, alerts/status use depth 10. Frames older than 500 ms or out-of-order detections are rejected before rules run. Source receipt timestamps are preserved through all stages. Viewer output becomes STALE if it stops receiving fresh results.

This first integration does **not** implement the proposal's `vision_msgs/Detection2DArray` or custom message packages yet. The board did not expose `vision_msgs` or a `colcon` executable during preflight. Standard String messages with explicit JSON schema version make the prototype runnable with the installed ROS environment, while typed interfaces and normal package installation remain follow-up work. JSON embeds JPEG data for simple frame alignment and adds avoidable serialization overhead.

## Reproduce

Use the existing RDK OS system Python and source ROS 2 in every terminal. No new packages were installed during this integration. The repository's `src/`, `launch/`, and `tests/` directories must keep their relative layout and be writable by the board user for Python cache files.

First start raw capture in one terminal:

```bash
cd /home/sunrise/edge_guardian_ros
python3 src/camera_preview.py --bind 192.0.2.10 --port 8080
```

If the existing raw preview already owns port 8080 and the camera, reuse it instead of starting a second owner. In another terminal:

```bash
source /opt/ros/humble/setup.bash
cd /home/sunrise/edge_guardian_ros
python3 -m unittest discover -s tests -v
ros2 launch ./launch/guardian_ros.launch.py port:=8081
```

The launch file starts four Python processes directly using ROS 2 launch. It does not require `colcon`. If any process exits, the launch shuts down the graph. Stop it with Ctrl+C. No automatic boot service has been installed.

When the IP changes, pass the new address explicitly:

```bash
ros2 launch ./launch/guardian_ros.launch.py bind:=BOARD_IP port:=8081 \
  source:=http://BOARD_IP:8080/stream.mjpg
```

Inspect the real graph and messages from a sourced terminal:

```bash
ros2 node list
ros2 topic list -t
ros2 topic echo /guardian/status --once
ros2 topic echo /diagnostics --once
```

## Measurement and remaining limits

Processing latency begins at JPEG receipt by the ROS camera node and ends after the viewer encodes the annotated JPEG. It includes ROS transport, BPU inference, tracking, and viewer work, but excludes sensor exposure, the raw capture service before ROS ingress, and browser/network display time. BPU latency measures forward-pass time only.

Subsequent capture tuning reached 15.004 FPS in a 45-second run with per-frame latency measurements; see [benchmark.md](benchmark.md) for results, exposure settings, raw evidence, and the simulated source-recovery test. November 30 subsequently completed a 30-minute fixed-angle run, ten assisted remove/place trials, a ten-minute empty-zone observation, and one physical USB recovery. [Detector buffer ownership was then corrected and validated](detector-memory-2026-11-30.md). Their linked reports define the limits of those observations. The [implementation status](implementation-status.md) reconciles the proposed and actual interfaces. A [five-minute microphone/camera hardware run](sensor-timing-2026-11-30.md) now documents actual application receipt timing alongside vision. [Short-entry validation](brief-crossings-2026-11-30.md) also observed five qualifying brief appearances without an early alert across eight attempts. Typed messages and duplicate/base64 image transport remain documented limitations. The [approved demonstration video](../media/README.md) is published; the final community/showcase submission remains pending. Source and evidence are included here with a [Quick Start](quick-start.md). The stock model/runtime warning and intermittent classification limitations remain documented in the earlier preview report.
