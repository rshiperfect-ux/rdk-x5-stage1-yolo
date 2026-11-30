# Stage 3 implementation status — 2026-11-30

Publication scope: this public edition includes reports, summary tables and eight approved scene stills. Raw CSV/JSON/JSONL, per-frame tracks, timestamps, system/IP logs and development screenshots remain private. Raw filenames mentioned below describe the locally retained experiment records; linked run directories contain public summary pages.

The Stage 2 proposal and architecture describe design targets. This page records the implementation actually checked on the RDK X5; it does not mark the Stage 3 submission complete.

| Stage 2 design | Current implementation / evidence | Remaining difference |
|---|---|---|
| BPU detection plus concurrent CPU tracking | Four separate ROS processes: camera ingestion, BPU detector, CPU tracker/rules, viewer; [actual graph](ros2-prototype.md) | No measured speedup claim against a sequential implementation |
| Raw Image, Detection2DArray and custom interfaces | CompressedImage camera topic; versioned String JSON for detections, tracks, alerts and status; DiagnosticArray for health | Typed custom packages are not implemented; JPEG base64 is duplicated through result topics |
| Separate rule, alert and metrics nodes | Rules run inside tracker; rendering/status/metric export inside viewer; benchmark runs separately | Six proposed responsibilities are consolidated into four ROS processes |
| Configurable polygons, classes and dwell via YAML | One rectangular zone, cell-phone class, confidence 0.4, dwell 2 s, three hits; defaults in `GuardianRules` | No YAML loader or interactive configuration; arbitrary polygons and general scene validation remain unimplemented |
| Acknowledge, mute and tracker-reset services | One alert latched until the observed zone has been empty for 2 s; restart resets state | Proposed services and speaker output are not implemented |
| Ignore entries shorter than dwell | [Five qualified short entries](brief-crossings-2026-11-30.md) across eight actual attempts caused no alert; two longer attempts alerted after 2 s | Fixed phone/angle/lighting; a near-boundary attempt is retained separately |
| Camera fault handling | Actual USB unplug/replug returned fresh output in 3.417 s after observed device return, with unchanged raw/ROS processes | One cycle in the tested scene; not a reliability rate |
| Stable long-running operation | 30-minute vision run; buffer-ownership correction followed by a ten-minute run with flat sampled detector RSS | Earlier 30-minute run predates the patch; a later near-three-hour process observation is not a continuous benchmark |
| Sensor fusion / timing | [Five-minute concurrent hardware test](sensor-timing-2026-11-30.md): 3,000 audio/timing messages, receipt-delta p95 109.710 ms, three controlled sound responses; microphone subsequently stopped | Application receipt times only; no hardware synchronization, sound classification or decision fusion |
| Local processing / privacy | BPU inference and rules execute on the board; no cloud inference or automatic video/audio files | LAN HTTP preview intentionally sends images to a viewing computer. ROS image/result topics also contain images; runtime is not authenticated for an untrusted network |
| Reproducible final release | Source, tests, summarized evidence and [Quick Start](quick-start.md) are included in this repository | Final public video, Discord post and showcase update remain |

## Interpreting the measurements

The [benchmark](benchmark.md) reports approximately 15 encoded outputs/s, BPU forward time and ROS-ingress-to-encoded-output time. The latter is **not** sensor-exposure-to-alert latency. A dwell alert intentionally waits at least two seconds, and physical object-entry times were not instrumented. The proposed p95 frame-to-alert target therefore cannot be marked achieved from the current processing-latency numbers.

[Ten assisted remove/place trials](zone-trials-2026-11-30.md) each produced one new alert, and the [empty-zone observation](empty-zone-2026-11-30.md) produced none. A later [short-entry experiment](brief-crossings-2026-11-30.md) observed five qualified short appearances with no alert across eight actual attempts, preserving longer and boundary observations. These are results for the fixed phone/lighting/angle, not a general detection-accuracy score.

The [audio timing prototype](audio-timing-prototype.md), now checked on hardware, compares application receipt stamps, not calibrated hardware timestamps. Its threshold is a level flag, not speech recognition or sound-event classification, and it does not affect vision alert decisions.

## Remaining execution order

1. Record and review the final demonstration using the [prepared script](stage3-demo-script-th.md).
2. Publish the actual video URL, then complete the final community announcement and showcase update before claiming Stage 3 submission complete.
