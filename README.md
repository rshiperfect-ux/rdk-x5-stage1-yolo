# RDK Edge Guardian — RDK X5 Assistive Vision

Robotics Dream Keeper Challenge 2026 Winter project. Stage 1 brings up an RDK X5, verifies network and SSH access, captures an image from a USB UVC camera, and runs YOLOv5 object detection on the RDK X5 BPU. Stage 2 develops that working baseline into **RDK Edge Guardian**, a privacy-first assistive vision system designed for continuous ROS 2 operation.

## Stage 3: run and review

Public evidence includes reports, summary tables, eight approved scene stills and the approved edited demonstration video. Raw telemetry and system/IP logs are excluded from the main branch. Network addresses in examples are illustrative; use your own board address.

**[Watch/download the 3:21 demonstration](https://raw.githubusercontent.com/rshiperfect-ux/rdk-x5-stage1-yolo/main/media/rdk-edge-guardian-stage3-2026-12-01.mp4)** · [Video details and Thai captions](media/README.md)

The 1080p video shows the actual board/camera and two continuous AI excerpts (41.59 s and 34.46 s), separated by a caption card. It has English text and no audio. The camera inventory label is obscured. Published benchmark results and their limits are explained separately from the recorded demonstration.

The selected public package passed all **34 unit/evidence tests** on the RDK X5. Dependency imports and launch-argument discovery also succeeded; see [package validation and limits](docs/public-package-validation.md).

Start with the **[Quick Start](docs/quick-start.md)** for clone, dependencies, launch, calibration, stop and recovery commands. The current implementation is a fixed-camera, cell-phone zone/dwell demonstration: four concurrent ROS 2 processes with YOLOv5s on the BPU and tracking/rules on the CPU. [Actual interfaces and scope](docs/implementation-status.md) distinguish it from the broader Stage 2 design.

| Measured check, November 30 | Result | Evidence |
|---|---|---|
| Fixed-phone vision run, 30 min | 15.007 FPS; 27,014 outputs | [Benchmark](docs/benchmark.md) |
| Patched detector, 10 min | 15.007 FPS; sampled detector RSS 127.789 MiB | [Memory correction](docs/detector-memory-2026-11-30.md) |
| Vision + scalar microphone, 5 min | 15.008 FPS; 3,000 audio/timing messages | [Receipt timing](docs/sensor-timing-2026-11-30.md) |
| Assisted dwell trials | One new alert in each of ten fixed-scene trials | [Trial report](docs/zone-trials-2026-11-30.md) |
| Qualified short appearances | Five without an early alert across eight actual attempts | [All attempts](docs/brief-crossings-2026-11-30.md) |
| Physical USB recovery | 3.417 s after observed device return; one cycle | [Recovery](docs/usb-recovery-2026-11-30.md) |

Model/runtime: YOLOv5s, 672×672 NV12, DNN 1.24.5 / HBRT 3.15.55 on the RDK X5 BPU. CPU work includes capture, postprocessing, ROS transport, tracking/rules and viewing. Results apply to the tested scene; processing latency excludes sensor exposure/raw capture/browser display. Camera/microphone timing uses application receipt stamps, not hardware synchronization or sound classification.

[Source and summarized evidence](evidence/README.md) are provided with their measurement limits. **The approved demonstration video is public; the final community announcement and Stage 3 showcase submission are pending.** The [Thai script](docs/stage3-demo-script-th.md) records the preparation plan and links to the published edit.

## Stage 2 design package

- [Project proposal](PROPOSAL.md) — scenario, users, capabilities, innovation, and measurable goals
- [AI and ROS 2 architecture](ARCHITECTURE.md) — data flow, module contracts, compute allocation, and failure handling
- [Engineering plan](ENGINEERING_PLAN.md) — BOM, five principal risks, repository plan, and validation strategy
- [Roadmap](ROADMAP.md) — dated path from design to the Stage 3 public demo

Stage 2 values are engineering **targets**, not measured results. Actual RDK X5 measurements will be recorded during Stage 3.

## Live AI prototype

A working camera-to-BPU live preview is now available. The latest version runs camera ingestion, BPU detection, CPU tracking/rules, and viewing in four ROS 2 processes. See [ROS 2 setup and verified graph](docs/ros2-prototype.md) and [earlier live-preview observations](docs/live-ai-preview.md). This remains a prototype; full benchmarking, final message interfaces, and Stage 3 evidence are still in progress.

The first [measured performance report](docs/benchmark.md) records improvement from 7.50 to 15.00 FPS after capture/exposure tuning, raw per-frame latency samples, and a simulated source-outage recovery test. Short benchmark results do not replace long-run reliability and accuracy testing.

On 2026-11-30, a fixed-angle stationary-phone run completed 30 minutes with 27,014 encoded frames at 15.007 FPS, no STALE status in 1,791 samples, and no additional alert after the pre-existing alert had latched. The [report and published summary](docs/benchmark.md#completed-30-minute-stationary-phone-run--2026-11-30) describe the measurement limits. [Ten operator-assisted remove/place trials](docs/zone-trials-2026-11-30.md) subsequently passed in the same scene, each with one new alert after CLEAR. A [ten-minute empty-zone check](docs/empty-zone-2026-11-30.md) recorded no additional alerts and identified detector memory behavior investigated below. One [physical USB camera recovery](docs/usb-recovery-2026-11-30.md) passed in 3.417 seconds after observed device return. Broader scenario validation remains outstanding; subsequent memory and sensor tests are described below.

Subsequent [buffer-ownership profiling and correction](docs/detector-memory-2026-11-30.md) removed reproduced temporary-array retention. The patched detector kept matching results on the checked images and sampled RSS of 127.789 MiB throughout a ten-minute live run at 15.007 FPS. The then-complete 19-test suite and six additional scalar sensor helper tests passed. A [five-minute camera/microphone hardware test](docs/sensor-timing-2026-11-30.md) then retained 15.008 FPS while measuring 3,000 scalar audio/timing messages. The report distinguishes application receipt timing from hardware synchronization. The microphone was stopped after the test; no audio file was recorded.

The [implementation status](docs/implementation-status.md) maps the Stage 2 design to actual interfaces, evidence, measurement limits and remaining submission work.

[Short-entry validation](docs/brief-crossings-2026-11-30.md) then observed five qualified brief phone appearances with no early alert across eight actual attempts. Longer and boundary appearances remain in the evidence; these fixed-scene results do not establish general accuracy. The final demonstration/submission is still pending.

## Result

The board successfully detected a mobile phone in a frame captured by the connected USB webcam.

![YOLOv5 result](evidence/yolo_camera_result_02.jpg)

## Hardware

- D-Robotics RDK X5
- 64 GB microSD card (58 GB usable capacity reported by Linux)
- Sunplus Full HD USB webcam (`1bcf:2283`)
- Windows development PC on the same Wi-Fi network

## Tested environment

- RDK OS: `3.2.3`
- Ubuntu: `22.04.5 LTS`
- Kernel: `6.1.83`
- Architecture: `aarch64`
- Python: system Python 3
- Tested Python / NumPy: `3.10.12` / `1.26.4`
- BPU Platform: `1.3.6`
- DNN Runtime: `1.24.5` / HBRT `3.15.55.0`
- OpenCV: `4.11.0`

## Repository layout

```text
rdk_stage1/
├── README.md
├── PROPOSAL.md
├── ARCHITECTURE.md
├── ENGINEERING_PLAN.md
├── ROADMAP.md
├── LICENSE
├── requirements.txt
├── docs/             # Quick Start, interfaces, reports and demo script
├── launch/           # Four-process ROS 2 launch
├── tests/            # Rules, timing, ownership and evidence checks
├── src/
│   ├── guardian_ros.py
│   ├── bpu_detector.py
│   ├── tracking_rules.py
│   ├── camera_preview.py
│   ├── guardian_audio.py
│   └── ...           # Benchmark/review tools and original YOLO sample
└── evidence/
    ├── ros2_benchmarks/
    ├── ssh_internet_evidence.png
    ├── system_sd_evidence.png
    ├── camera_evidence_02.jpg
    ├── yolo_camera_result_02.jpg
    └── yolo_camera_result_02.log
```

## 1. Connect to the board

Find the board IP address on its local terminal with `ip -4 -br addr show`, then connect from Windows PowerShell:

```powershell
ssh sunrise@<RDK_IP_ADDRESS>
```

Do not publish passwords, Wi-Fi credentials, private keys, tokens, or device serial numbers.

## 2. Verify the system and camera

```bash
cat /etc/version
uname -a
lsblk -o NAME,SIZE,TYPE,MOUNTPOINTS
lsusb
v4l2-ctl --list-devices
```

Expected camera nodes on this setup:

```text
/dev/video0
/dev/video1
```

## 3. Capture a camera frame

The webcam supports MJPEG at 1920x1080 and 30 FPS. Capture one frame:

```bash
mkdir -p ~/rdk_stage1

v4l2-ctl -d /dev/video0 \
  --set-fmt-video=width=1920,height=1080,pixelformat=MJPG \
  --set-parm=30 \
  --stream-mmap=3 \
  --stream-skip=10 \
  --stream-count=1 \
  --stream-to=~/rdk_stage1/camera_evidence.jpg
```

## 4. Run YOLOv5 on the BPU

The model supplied by this RDK OS image is located at:

```text
/app/pydev_demo/models/yolov5s_672x672_nv12.bin
```

Copy the script to the board and run:

```bash
python3 src/yolo_camera_evidence.py \
  --input ~/rdk_stage1/camera_evidence.jpg \
  --output ~/rdk_stage1/yolo_result.jpg \
  --score-threshold 0.4 2>&1 | tee ~/rdk_stage1/yolo_result.log
```

Successful BPU execution prints lines similar to:

```text
[BPU_PLAT]BPU Platform Version(1.3.6)!
[DNN] Runtime version = 1.24.5_(3.15.55 HBRT)
name: cell phone
```

## Evidence

- [SSH and internet connectivity](evidence/ssh_internet_evidence.png)
- [RDK OS and SD-card layout](evidence/system_sd_evidence.png)
- [USB camera frame](evidence/camera_evidence_02.jpg)
- [YOLOv5 BPU result](evidence/yolo_camera_result_02.jpg)
- [BPU inference log](evidence/yolo_camera_result_02.log)

## Troubleshooting

### SSH times out

- Confirm the PC and RDK X5 are on the same subnet.
- Test the board with `ping <RDK_IP_ADDRESS>`.
- Test SSH port 22 from PowerShell with `Test-NetConnection <RDK_IP_ADDRESS> -Port 22`.
- Pass only one host to SSH: `ssh sunrise@<RDK_IP_ADDRESS>`.

### Camera is not listed

- Connect the webcam to a USB Type-A host port on the RDK X5.
- Check `lsusb`, `ls -l /dev/video*`, and `v4l2-ctl --list-devices`.
- Try `/dev/video1` if `/dev/video0` is not the capture node.

### Camera is busy

Close any live-preview application that already owns `/dev/video0`, then retry the capture.

### No objects are detected

- Use a well-lit scene and a COCO class such as a person, bottle, chair, or mobile phone.
- Keep the object fully visible and avoid placing it too close to the lens.
- Lower `--score-threshold` only when necessary.

### BPU model/runtime warning

The tested RDK OS image reports a model-builder/runtime version warning. Inference still completed on this board, but production deployments should use a model built with the matching OpenExplorer/BPU SDK version.

## Attribution

`src/yolo_camera_evidence.py` is adapted from the Apache-2.0-licensed D-Robotics YOLOv5 sample included in the RDK OS image. The original D-Robotics copyright and license header are retained.
