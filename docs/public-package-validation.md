# Public package validation — November 30, 2026 (Asia/Bangkok)

The selected public package was transferred to a separate directory on the participant's RDK X5 and checked independently of the running live system.

| Check | Result |
|---|---|
| `python3 -m unittest discover -s tests -v` | 34 tests passed, 0.230 seconds |
| Imports: OpenCV, NumPy, rclpy, hobot_dnn.pyeasy_dnn | Succeeded |
| `ros2 launch ./launch/guardian_ros.launch.py --show-args` | Succeeded; loopback bind/source defaults and port 8082 displayed |
| Public source comparison | Only site-specific address defaults changed to loopback in eight source/launch files; processing algorithms unchanged |
| Public evidence selection | Reports, summary tables and eight approved stills; raw telemetry and system/IP logs excluded |

Tests cover tracking/rules, benchmark statistics, native buffer ownership, scalar audio/timing helpers and rejection of invalid recovery/short-entry evidence. These checks did not open another USB-camera owner or activate a microphone.

The longer live benchmarks in the reports were collected before packaging, using the same processing logic with the deployment's explicit LAN address. This package check is not a second hardware soak or a model-accuracy evaluation. Follow the [Quick Start](quick-start.md), pass the board's own address explicitly, and remeasure your own scene.
