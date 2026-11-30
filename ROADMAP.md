# RDK Edge Guardian — Roadmap

This roadmap is dated from the Stage 2 work start on November 19, 2026. Required camera-first work is scheduled before optional audio work.

| Date | Milestone | Work and evidence | Exit criterion |
|---|---|---|---|
| Nov 19 | Scope locked | Proposal, measurable targets, privacy/safety boundary | Camera-first MVP and stretch scope are clearly separated |
| Nov 20 | Architecture reviewed | Data flow, ROS 2 graph, module interfaces, compute allocation | Every required node has inputs, outputs, rates, and failure behavior |
| Nov 21 | Engineering plan reviewed | BOM, top five risks, repository plan, test scenarios | No new camera required; optional purchases have fallbacks |
| Nov 22–23 | ROS 2 skeleton | Packages/interfaces, YAML config, launch file, synthetic rule tests | Nodes launch and rule logic can be tested without hardware |
| Nov 24 | Board baseline | Camera enumeration, optional audio check, ROS 2 version, sustained capture test | Hardware choices and actual device paths are recorded |
| Nov 25 | Stage 2 publication | Push documents, update showcase PR, publish Discord summary/permalink | All six official deliverables have public links |
| Nov 26 | Buffer and Stage 2 close | Fix reviewer/community feedback and archive evidence | Submission remains reproducible from README |
| Nov 27–30 | Continuous BPU detector | USB camera to BPU detector node with timestamps/diagnostics | Stable live detections and raw latency log |
| Dec 1–3 | Tracking and zone rules | Concurrent CPU tracker, zone state machine, alert output | Scripted enter/dwell/exit scenario passes |
| Dec 4–5 | Reliability | Watchdog, bounded queues, camera reconnect, offline run | Recovery and stale-data behavior are demonstrated |
| Dec 6 | Scope gate | Decide whether optional audio is viable | Audio retained only if core system is stable |
| Dec 7–9 | Benchmark and test | Five-minute benchmark, 20 scenario trials, 30-minute soak test | FPS, p95 latency, success/false-alert and recovery metrics published |
| Dec 10–11 | Demo recording | Record 3–7 minute story with >=30 seconds continuous AI | Video clearly shows hardware, BPU, tracking, alert and metrics |
| Dec 12–13 | Documentation | Setup, architecture, safety/privacy, benchmark, troubleshooting | A new user can reproduce the demo from public instructions |
| Dec 14 | Final submission | Update Discord and showcase PR with Stage 3 links | All official Stage 3 deliverables linked |
| Dec 15 | Final buffer | Correct broken links or organizer-requested details | Submission complete before final close |

## Measured progress — November 30

The dates above are the original design schedule. Actual progress is recorded separately here:

- Stage 2 showcase [PR #13](https://github.com/D-Robotics/Robotics-Dream-Keeper-Challenge-Winter/pull/13) was merged on November 20.
- Four ROS 2 processes run the camera ingress, BPU detector, CPU tracker/rules, and viewer. The prototype uses CompressedImage and versioned JSON String interfaces; the proposed typed detection/custom messages are not implemented yet.
- A 30-minute fixed-angle stationary-phone run completed with 27,014 encoded frames at 15.007 FPS and no additional alert after the existing latch. See [benchmark evidence and scope](docs/benchmark.md).
- Ten assisted remove/place trials passed with CLEAR before placement and one new alert per trial. See [trial records and limitations](docs/zone-trials-2026-11-30.md).
- A ten-minute empty-zone check completed with 9,005 encoded outputs and no additional alerts. See [scope and memory follow-up](docs/empty-zone-2026-11-30.md).
- After four synthetic observer checks, one [physical USB camera unplug/replug](docs/usb-recovery-2026-11-30.md) recovered without an application restart in 3.417 seconds after observed device return. The empty-zone alert count stayed unchanged.
- [Detector buffer ownership](docs/detector-memory-2026-11-30.md) was corrected and validated against the original: exact checked-image detection equivalence, the 19-test suite passing, and stable sampled detector RSS over ten minutes of live processing.
- After six audio/timing helper tests, a [five-minute concurrent camera/microphone hardware test](docs/sensor-timing-2026-11-30.md) recorded 3,000 audio/timing messages with no missing audio sequence numbers and 15.008 FPS vision. Application receipt timing is documented; hardware synchronization and acoustic decision fusion are not claimed. Microphone capture was stopped and verified off afterward.

- [Short-entry validation](docs/brief-crossings-2026-11-30.md) found five qualified detected appearances without an early alert across eight total attempts. Two longer attempts alerted after the two-second threshold; a boundary attempt is retained separately. Nine evidence-check regression tests passed.

Source, summarized evidence, reproducible commands and the [approved edited demonstration](media/README.md) are included. The next gate is completing the final community announcement and showcase submission links. [Implementation status](docs/implementation-status.md) reconciles actual interfaces with the proposal. A successful benchmark or recovery test alone does not establish Stage 3 completion.

## Weekly decision gates

- **Nov 23:** If ROS 2 packaging is delayed, keep custom interfaces minimal and prioritize the detector-to-alert path.
- **Nov 30:** If 10 FPS is not reached, reduce input resolution/rate before adding features.
- **Dec 6:** Optional audio is cancelled unless detection, tracking, alerts, metrics, and recovery already work.
- **Dec 11:** No new features after recording begins; only evidence, documentation, and defect fixes.

## Public progress evidence

Each milestone will be represented by at least one reproducible artifact: a commit, configuration file, test result, benchmark log, screenshot, short clip, or documented command. Claims will be labelled as either **target** or **measured result**.
