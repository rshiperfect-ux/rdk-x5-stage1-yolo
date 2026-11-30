# RDK X5 hardware preflight — 2026-11-19

Publication scope: this public edition includes reports, summary tables and eight approved scene stills. Raw CSV/JSON/JSONL, per-frame tracks, timestamps, system/IP logs and development screenshots remain private. Raw filenames mentioned below describe the locally retained experiment records; linked run directories contain public summary pages.

Read-only checks performed over SSH against the participant's board.

| Check | Observed result |
|---|---|
| Architecture/kernel | aarch64, Linux 6.1.83 |
| ROS 2 | Humble installed; `ros2 pkg list` runs successfully |
| Core ROS interfaces | sensor_msgs, diagnostic_msgs, std_msgs, std_srvs, rclpy, cv_bridge present |
| vision_msgs | Not present in the inspected ROS environment; dependency must be resolved before detector integration |
| Camera | Sunplus Full HD webcam, USB ID 1bcf:2283 |
| Video devices | /dev/video0 and /dev/video1 |
| Advertised capture modes | MJPEG 640x480, 800x600, 1280x720 and 1920x1080 support 30 FPS |
| Camera audio enumeration | Full HD webcam USB Audio capture device is present |
| BPU model file | /app/pydev_demo/models/yolov5s_672x672_nv12.bin exists (7,869,912 bytes) |
| Root storage | 57 GB total, 47 GB available |
| Memory | 6.9 GiB total, approximately 6.3 GiB available at inspection |

## Interpretation and remaining checks

Device enumeration confirms that the OS sees the camera and a USB audio capture interface. Advertised frame rates are capabilities, not measured sustained performance. Audio capture quality, sustained camera FPS, current BPU inference behavior, and integrated ROS 2 operation have not yet been tested in this preflight.

Next: measure camera capture, confirm Python/runtime dependencies, resolve the missing detector message package, and implement a timestamped ROS 2 camera/detector pipeline. Microphone availability is promising but does not yet prove usable audio input.
