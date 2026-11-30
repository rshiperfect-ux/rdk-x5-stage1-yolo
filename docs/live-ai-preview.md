# Live AI prototype

Publication scope: this public edition includes reports, summary tables and eight approved scene stills. Raw CSV/JSON/JSONL, per-frame tracks, timestamps, system/IP logs and development screenshots remain private. Raw filenames mentioned below describe the locally retained experiment records; linked run directories contain public summary pages.

Historical report for the earlier sequential preview. The current release uses the [four-process ROS 2 graph](ros2-prototype.md) and [Quick Start](quick-start.md), with later measurements in [benchmark.md](benchmark.md). Statements below about missing ROS integration and 7–8 FPS describe that earlier implementation.

## Verified behavior

The RDK X5 continuously runs the existing YOLOv5s 672x672 NV12 model on the BPU. An HTTP MJPEG page displays annotated frames, labels, processing FPS, BPU forward-pass duration, and local processing time. The model loads once per process.

The raw UVC preview owns the camera. A separate input thread consumes that preview into a single latest-frame slot; one inference worker processes the newest available frame. This avoids competing USB-camera owners and accumulation of old input frames. No video is recorded by either service.

## Run on the board

Copy `camera_preview.py`, `yolo_camera_evidence.py`, `bpu_detector.py`, `tracking_rules.py`, and `ai_live_preview.py` into the same directory. The original sample's license header must remain intact. Required dependencies are OpenCV, NumPy, the RDK `hobot_dnn` Python runtime, and `/usr/lib/libpostprocess.so` already supplied in the tested RDK OS.

Start the raw preview in one terminal (replace the address with the current board LAN IP):

```bash
python3 camera_preview.py --bind 192.0.2.10 --port 8080
```

Start continuous inference in a second terminal:

```bash
python3 ai_live_preview.py --bind 192.0.2.10 --port 8081 \
  --source http://192.0.2.10:8080/stream.mjpg
```

Open `http://192.0.2.10:8081/` from a PC on the same trusted LAN. These temporary HTTP services have no authentication and must not be exposed to the internet. Stop each terminal process with Ctrl+C. A board restart stops the services; no boot service has been installed.

## Endpoints

- `/`: live annotated viewer.
- `/stream.mjpg`: continuous annotated MJPEG.
- `/status.json`: current counters and metrics; reports STALE on error or old output.
- `/snapshot.jpg`: most recent annotated JPEG, or HTTP 503 when no fresh frame exists.

## Initial observations

The first continuous run showed approximately 7–8 processed FPS (the page showed 7.5 FPS), with BPU forward passes around 20–28 ms and receive-to-encode processing samples around 66–77 ms. Frame counters increased continuously, including from 191 to 230 during browser inspection. These are short-run observations, not a full benchmark or p95 claim.

The upright phone was detected as `cell phone` (one observed frame showed 0.43 confidence). Background cushions were incorrectly classified as `cat` or `dog` in some frames. Therefore confidence thresholds, allowed classes, temporal confirmation, and validation scenarios still need tuning before alerts are enabled. Do not interpret each box as a verified hazard.

The stock model/runtime compatibility warning remains present. Continuous execution succeeded, but this does not establish model accuracy across all scenes. A compatible rebuilt model remains the planned mitigation.

## Metric boundaries and remaining work

FPS is calculated over the most recent 120 output completions. BPU time covers `model.forward` only. Processing time begins when a complete JPEG is received from the source stream and ends after annotated encoding. It excludes sensor exposure, upstream capture/encoding/transport, and browser rendering, so it is not end-to-end latency.

This release has CPU track IDs and visual zone/dwell alerts, but no ROS 2 integration, audio fusion, or full benchmark report yet. Detection and tracking currently run sequentially in one worker, so this does not yet demonstrate separate concurrent perception and tracking workloads. The observed 7–8 FPS is below the proposed 10 FPS minimum; profiling and optimization are still needed. The next implementation step is timestamped ROS 2 publication and a separate tracking workload, followed by scenario tests.

## Tracking and zone update

The preview defaults to `--classes 'cell phone'` and `--dwell 2`. This filters the displayed/decision classes; it does not retrain YOLO or fix its underlying classification errors. The central rectangle spans normalized coordinates `(0.2, 0.1, 0.8, 0.95)`. A box counts as inside when its center is inside this rectangle.

Greedy class-aware IoU association retains a temporary ID for up to 1.5 seconds without a match. Three matching observations confirm a track. Missing observations longer than 0.35 seconds reset an unfinished dwell timer. These IDs are not persistent identities.

Alerts are now latched at zone level independently of track IDs. A new ID alone cannot re-arm the zone. Re-arming requires two seconds of continuously processed frames with no target detected inside the zone. The HOLD state retains the previous alert while confirmation is missing. A source timestamp gap exceeding one second resets the empty-zone timer: missing input must not count as empty observations. Long classification failures of two seconds or more can still resemble an empty zone, so this remains an advisory prototype rather than verified occupancy sensing.

The page shows CLEAR, DWELL, ALERT, or HOLD, the alert count, and current confirmed track IDs. An outdated output/error reports STALE. Alerts change the rectangle and status color and print structured console events; no sound is generated.

Eleven synthetic rule tests passed on the RDK X5 with Python unittest, covering stable IDs, single dwell events, class/confidence filtering, gap reset, expiry, zone exit, one-to-one matching, monotonic timestamps, short-dropout suppression, new-ID suppression, empty-zone re-arming, and source-outage handling. To run them from the repository:

```bash
python3 -m unittest discover -s tests -v
```

During the first integrated camera run, track 1 generated an actual phone dwell event after approximately 2.13 seconds. A short-dropout duplicate-alert issue was observed, then fixed and regression-tested. Further physical enter/exit/reentry trials are still required; synthetic tests do not establish real-scene success rate.

### Follow-up physical trial

After the participant reported completing the remove/reinsert trial, console observations showed the cumulative alert count advancing from 1 to 5, with later alerts associated with track IDs 2, 4, 8, and 11. Dwell samples were approximately 2.13–2.15 seconds and processing remained around 7.5 FPS. This demonstrates additional dwell events but does **not** establish a successful single-reentry test: there were multiple new track IDs and missing detections, and the physical actions were not synchronized with the log. The test is inconclusive for one-alert-per-reentry behavior. Detection continuity and long-dropout re-arming must be improved and a timestamped, controlled trial repeated before claiming scenario success.

The subsequent zone-level latch revision addresses duplicate events caused solely by ID churn and lengthens track retention from 0.8 to 1.5 seconds. Its 11-test board run passed in 0.029 seconds. Physical still-object stability must be evaluated separately from the synthetic tests; this revision does not claim to fix the model's intermittent classification errors.

In the first still-phone observation after this revision, the alert count stayed at 1 from the initial dwell event through approximately one minute (448 processed frames at about 7.5 FPS). The phone retained ID 1 and the annotated dwell display reached about 60 seconds. The initial alert occurred at 2.007 seconds. Evidence: `evidence/live_zone_latch_stability.jpg`. This is a short stationary-scene check, not a complete remove/reinsert, false-alert, or long-run reliability benchmark.

### One successful remove/reinsert observation

After the participant completed the next instructed removal/reinsertion, console samples showed: alert count 1 with track 1 through frame 761; CLEAR with no detected target at frame 799; one new alert for track 2 at 2.004 seconds dwell; alert count 2 at frames 837, 875, 913, 951, and 989. Processing stayed near 7.5 FPS and the sampled status was LIVE without errors. This single observed trial matches the expected one-increment behavior. It is not a multi-trial success-rate measurement and does not establish overall Stage 3 completion.
