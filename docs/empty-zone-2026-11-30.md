# Empty-zone observation — 2026-11-30

Publication scope: this public edition includes reports, summary tables and eight approved scene stills. Raw CSV/JSON/JSONL, per-frame tracks, timestamps, system/IP logs and development screenshots remain private. Raw filenames mentioned below describe the locally retained experiment records; linked run directories contain public summary pages.

The operator removed the phone and kept the camera angle and lighting unchanged. Initial status was LIVE/CLEAR with no reported phone and cumulative alert count 12. Original stills before and after the run show the empty phone position. No video or audio was recorded.

| Measurement | Observed result |
|---|---:|
| Run duration | 600.005 seconds |
| Encoded output frames | 9,005 |
| Output FPS | 15.008 |
| LIVE / CLEAR status samples | 598 / 598 |
| Status samples reporting a phone | 0 |
| Per-output cumulative alert count | 12 throughout |
| Additional alerts | 0 |
| Maximum gap between encoded outputs | 85.44 ms |
| BPU forward mean / p95 | 18.79 / 19.11 ms |
| ROS-ingress-to-output mean / p95 | 119.88 / 123.74 ms |
| Highest sampled temperature across two thermal zones | 71.92 °C |

**This empty-scene check passed:** no new alert was observed in the ten-minute window. Viewer and source frame counters remained increasing in the saved output rows. Local CSV/status counts matched the run summary.

The [public summary and approved boundary stills](../evidence/ros2_benchmarks/empty_zone_20261130_182917/) accompany this report. Raw frame/status/resource records and protocol are retained privately. The run was approximately 17:29:17–17:39:17 Asia/Bangkok.

This is one background/lighting condition and a user-confirmed empty scene, not a general false-positive-rate estimate. Status samples are approximately one second apart. Timing starts at ROS JPEG receipt and excludes sensor exposure, raw capture encoding, and browser display. No Stage 3 completion or physical recovery claim follows from this check alone.

## Longer-session memory follow-up

During the already-running session, two process snapshots in `process_memory.log` showed the detector process RSS increasing from 1,979,144 KiB to 2,004,476 KiB over approximately 156 seconds. The detector had been running for about 111–114 minutes at those snapshots. The capture and other ROS processes were broadly stable over this interval. The cause is not established; sustained detector memory growth needs profiling before claiming indefinite unattended operation. These process snapshots do not invalidate the measured output/alert observations above, but the ten-minute result does not prove memory stability.

Subsequent [buffer-ownership profiling and a patch](detector-memory-2026-11-30.md) reproduced retained temporary owners and reduced measured memory use. That later report includes independent equivalence tests and patched live RSS observations; the numbers above describe the earlier implementation.
