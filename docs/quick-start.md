# Stage 3 Quick Start

This runs the current four-process ROS 2 implementation on an RDK X5. The original [Stage 1 single-image instructions](../README.md#1-connect-to-the-board) remain available separately.

The public code defaults to loopback addresses. Pass the board LAN address explicitly as shown below; `192.0.2.10` is an example only. The original board experiment used the same processing logic with a site-specific address.

## Tested dependencies

RDK OS 3.2.3, Ubuntu 22.04.5, aarch64 kernel 6.1.83, ROS 2 Humble, Python 3.10.12, NumPy 1.26.4 and OpenCV 4.11.0. The board supplies `hobot_dnn` DNN 1.24.5 / HBRT 3.15.55, BPU platform 1.3.6 and `/usr/lib/libpostprocess.so`. [Runtime versions and file hashes](../evidence/stage3_runtime_versions.json) identify the measured environment. Reuse the RDK OS runtime; this project does not install or replace vendor packages. Model and runtime binaries are not redistributed here.

Required ROS packages are `rclpy`, `sensor_msgs`, `std_msgs`, `diagnostic_msgs`, `launch` and `launch_ros`. `vision_msgs`, custom message generation and `colcon` are not required by this direct-script launch. Linux tools `git`, `v4l2-ctl` and optionally `arecord` must be available. This prototype is not packaged as an ament installation; there is no separate build step.

## Clone and check

Run these on the board, using a fresh directory:

```bash
git clone https://github.com/rshiperfect-ux/rdk-x5-stage1-yolo.git
cd rdk-x5-stage1-yolo
source /opt/ros/humble/setup.bash
export BOARD_IP=192.0.2.10  # replace with this board's LAN IPv4 address
python3 -c 'import cv2, numpy, rclpy; from hobot_dnn import pyeasy_dnn; print("Dependencies available")'
test -r /app/pydev_demo/models/yolov5s_672x672_nv12.bin
test -r /usr/lib/libpostprocess.so
v4l2-ctl --list-devices
python3 -m unittest discover -s tests -v
```

The deployed model is YOLOv5s, 672×672 NV12. A stock model-builder/runtime warning occurs in the tested OS; real BPU execution succeeded, but the warning is not claimed resolved.

## Launch and view

In terminal 1, from the clone, start the only USB-camera owner:

```bash
python3 -u src/camera_preview.py --device /dev/video0 \
  --bind "$BOARD_IP" --port 8080 --fps 30 --exposure-ms 30
```

In terminal 2, set the same `BOARD_IP`, source ROS, and start the graph:

```bash
cd ~/rdk-x5-stage1-yolo
source /opt/ros/humble/setup.bash
export BOARD_IP=192.0.2.10  # replace as above
ros2 launch ./launch/guardian_ros.launch.py bind:="$BOARD_IP" port:=8081 \
  source:="http://$BOARD_IP:8080/stream.mjpg"
```

Open `http://BOARD_IP:8081/` on a computer on the same trusted LAN. Port 8080 gives the raw view. Requested capture is 30 FPS; the measured camera output with this exposure was about 15 FPS. The default launch port is 8082, so the explicit `port:=8081` above matters.

No internet/cloud service is needed for inference after setup. The LAN viewers and ROS image topics do transmit images to connected clients. HTTP has no authentication; use a trusted network and do not expose these ports publicly. Neither normal viewer records video/audio automatically.

## Calibrate the scene

Keep the camera fixed, the phone fully visible and its screen off, with adequate lighting. The tested central rectangle spans `(0.2, 0.1, 0.8, 0.95)` of image width/height. Membership uses the bounding-box center. ROS tracker defaults in `src/tracking_rules.py` are cell-phone class, confidence 0.4, three hits for confirmation, two-second dwell, 0.35-second detection grace and two seconds of observed emptiness to re-arm. These are source defaults, not YAML/UI settings.

Confirm the page reaches CLEAR before each trial. A short appearance should not alert; an observed, sufficiently continuous phone dwell should produce one alert, retained as HOLD through brief detection loss. Remove the phone until the scene is CLEAR before another entry. IDs are temporary. Class confusion or missed detections can reset an unfinished dwell; the system is an advisory demonstration, not a certified hazard monitor.

## Observe and benchmark

In another sourced terminal:

```bash
ros2 node list --no-daemon --spin-time 3
ros2 topic list -t
ros2 topic echo /guardian/status --once
ros2 topic echo /diagnostics --once
python3 src/benchmark_live.py --url "http://$BOARD_IP:8081" \
  --seconds 300 --output evidence/my_new_benchmark
```

Choose a new output directory for each benchmark. It saves per-output frame times, sampled statuses and a summary. BPU forward time and ROS-ingress-to-encoded-output time exclude sensor exposure, upstream raw capture and browser display; they are not full sensor-to-alert latency. Read the [benchmark](benchmark.md), [actual interfaces](ros2-prototype.md), [implementation status](implementation-status.md) and [evidence index](../evidence/README.md) before comparing numbers.

## Optional second sensor

Microphone use is opt-in for each agreed session. The default launch above leaves it off. After informing the operator, start `guardian_audio.py align` and `capture` in separate sourced terminals as described in [audio/timing instructions](audio-timing-prototype.md). That feature publishes only scalar levels and compares application receipt timestamps; it is not hardware synchronization or sound classification. The [hardware report](sensor-timing-2026-11-30.md) documents the tested behavior, clipping and clean capture shutdown.

## Stop, recover and shut down

Press Ctrl+C in the microphone capture terminal first, if used; its owned `arecord` child exits. Stop the optional alignment terminal too when no longer needed. Press Ctrl+C in the ROS launch terminal, then the raw-capture terminal. No boot service is installed. This version has no motor or physical actuator.

If the camera is unplugged, the viewer must show STALE instead of claiming the old frame is fresh. Reinsert the same camera and wait for fresh frames. The tested single USB cycle recovered automatically; [recovery scope and limits](usb-recovery-2026-11-30.md) include the measured 3.417-second time after observed device reappearance. If it does not recover, check `/dev/video*`, cabling and raw port 8080. Stop the existing graph/capture before starting replacements; do not open a second capture process on the same camera. Device renumbering or IP changes require updating launch arguments.

To power down deliberately, stop the runtime and run `sudo shutdown -h now`. Wait until the board has halted before disconnecting power. Power-loss recovery and unattended startup are not validated.
