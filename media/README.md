# RDK Edge Guardian demonstration

**[Watch/download the public video](https://raw.githubusercontent.com/rshiperfect-ux/rdk-x5-stage1-yolo/main/media/rdk-edge-guardian-stage3-2026-12-01.mp4)**

If the browser downloads the MP4 instead of playing it, open the downloaded file in a video player. [Thai subtitle file](rdk-edge-guardian-stage3-th.srt) is available separately; English explanations are visible in the video itself.

The participant approved public GitHub publication of this edited video. It is approximately **3 minutes 21 seconds**, presented at **1920×1080**, with no audio track. It shows the actual RDK X5 and USB camera, ROS/BPU/CPU architecture, real phone dwell alerts, measured benchmark summaries and known limitations. The camera inventory label is obscured and original ambient audio is omitted.

## Real AI excerpts

Two excerpts from the same 90-second recording are presented, separated by a caption card:

| Excerpt | Continuous duration | Observed behavior |
|---|---:|---|
| First dwell and clear | 41.59 seconds | Empty zone, detected phone, dwell alert, removal and CLEAR |
| Second entry and re-arm | 34.46 seconds | A second entry, a new alert, removal and CLEAR |

The excerpts are not accelerated. Original on-image source frame watermarks and zone/alert counters remain visible. Source-frame order was checked against saved viewer completion times to correct bursty timestamps introduced by the initial MJPEG recording. Captioning, scaling and delivery encoding preserve the demonstrated timeline; raw footage and timing logs are not included in this public edition.

Benchmark/sensor/recovery figures shown later in the video refer to the separately documented experiments, not an assertion that every scenario was repeated in the video. In particular, the USB recovery section summarizes the earlier single measured cycle; it does not show a new live unplug/replug.

See the [benchmark](../docs/benchmark.md), [sensor receipt-timing report](../docs/sensor-timing-2026-11-30.md), [recovery scope](../docs/usb-recovery-2026-11-30.md) and [actual implementation status](../docs/implementation-status.md). Results are for the tested phone/angle/lighting, not a general accuracy or safety guarantee.

The video has been checked for duration, resolution, absence of audio, successful full-file decoding and readable scene/summary content. Delivery metadata and checksum are in `video-metadata.json`. This publication alone is not a completed Stage 3 community/showcase submission or an organizer acceptance.
