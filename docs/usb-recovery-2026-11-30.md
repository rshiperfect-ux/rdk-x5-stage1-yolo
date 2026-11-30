# Physical USB camera recovery — 2026-11-30

Publication scope: this public edition includes reports, summary tables and eight approved scene stills. Raw CSV/JSON/JSONL, per-frame tracks, timestamps, system/IP logs and development screenshots remain private. Raw filenames mentioned below describe the locally retained experiment records; linked run directories contain public summary pages.

One operator-performed camera unplug/replug was observed while the existing capture process and four ROS 2 nodes remained running. The phone had already been removed, so this was an empty-zone recovery test. The observer recorded device presence and raw/viewer HTTP status; it did not control or restart the camera and did not record video/audio.

## Observed result

| Check | Result |
|---|---|
| Device removal | Both `/dev/video0` and `/dev/video1` disappeared |
| Outage handling | Raw capture reported camera unavailable/retrying; viewer became STALE |
| Stale snapshot protection | `/snapshot.jpg` returned HTTP 503 during the outage |
| Device return | Both video nodes reappeared |
| Capture reconnect | Reopen counter 1 → 2; capture PID stayed 4189 |
| Stable fresh output | Three consecutive advancing raw/viewer samples with frame ages below 1 second |
| Recovery after observed device return | **3.417 seconds**, within the proposed 15-second target |
| Alert count | 12 throughout the observation |
| Final runtime | LIVE, approximately 15 FPS |

The device was observed missing for approximately 102.78 seconds. The full observer session lasted 152.77 seconds and contains 585 status samples; these durations include operator coordination and are not recovery latency.

The existing browser tab was observed STALE with image watermark frame 105375, then LIVE with watermark frame 105944 after replug. The assistant did not navigate or reload the tab during this transition. A later annotated still (frame 106917) was saved separately after the test; it is not the first recovered frame. ROS processes retained their existing PIDs.

The [public summary and approved final still](../evidence/ros2_benchmarks/usb_recovery_20261130_184203/) accompany this report. Raw observer samples, logs, confirmations, statuses, process/node lists and browser screenshots remain private.

## Scope and limits

- Timing starts at polled video-device reappearance and ends at the third advancing fresh output, using the board monotonic clock. Sequential HTTP observations and the polling interval add delay; this is not an electrical USB-event timestamp or full sensor-to-browser latency.
- One physical camera cycle passed in an empty scene. This does not establish occupied-zone behavior, device renumbering, every USB fault, or power-loss recovery.
- This result is separate from the earlier controlled SIGSTOP/SIGCONT source-pause test.
- Four synthetic observer checks passed before the physical run: process pause alone, frozen LIVE counters, and stale frames must not pass; a real device cycle with advancing fresh data can pass.
- Historical memory observations are documented in [the empty-zone report](empty-zone-2026-11-30.md); the later [ownership correction](detector-memory-2026-11-30.md) includes equivalence and live memory checks.
