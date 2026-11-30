# Operator-assisted zone entry trials — 2026-11-30

Publication scope: this public edition includes reports, summary tables and eight approved scene stills. Raw CSV/JSON/JSONL, per-frame tracks, timestamps, system/IP logs and development screenshots remain private. Raw filenames mentioned below describe the locally retained experiment records; linked run directories contain public summary pages.

Ten remove/place trials were completed using one phone, the same fixed camera angle, and the existing 2-second dwell / 2-second clear rules. The operator confirmed each removal and placement in chat. Instructions and confirmations were marked on the board; ROS tracking metadata and alert events were recorded independently. The collector saved no video or audio. A separate annotated still was captured after the session.

Each reviewed trial required CLEAR after the removal instruction and before the placement instruction, an unchanged alert counter while CLEAR, and exactly one alert in the remove-to-trial-end window, occurring after the placement instruction with the expected next counter value.

| Trial | CLEAR before placement | Counter before → after | Alert events | Reported confirmed dwell (s) |
|---|---|---|---:|---:|
| 1 | Yes | 2 → 3 | 1 | 2.0655 |
| 2 | Yes | 3 → 4 | 1 | 2.0623 |
| 3 | Yes | 4 → 5 | 1 | 2.0004 |
| 4 | Yes | 5 → 6 | 1 | 2.0655 |
| 5 | Yes | 6 → 7 | 1 | 2.0652 |
| 6 | Yes | 7 → 8 | 1 | 2.0617 |
| 7 | Yes | 8 → 9 | 1 | 2.0663 |
| 8 | Yes | 9 → 10 | 1 | 2.0675 |
| 9 | Yes | 10 → 11 | 1 | 2.0619 |
| 10 | Yes | 11 → 12 | 1 | 2.0659 |

**Observed result: 10/10 scripted trials passed the checks above.** Ten alert messages were recorded, with no additional alerts in these trial windows. The collector received 26,249 track messages and 51 operator markers over 1,749.67 seconds. Reported dwell averaged 2.0582 seconds (minimum 2.0004, maximum 2.0675).

A [public run summary and approved final still](../evidence/ros2_benchmarks/zone_trials_20261130_175627/) accompany the trial table. Raw tracks, alert events, operator markers and status logs are retained privately. Local row counts matched the collector summary. The collector stopped after trial ten; vision continued running.

## Limits

- These are ten assisted trials in one scene with one object, not a general detection-accuracy estimate or a guarantee under different lighting/backgrounds.
- Operator markers represent instructions and chat confirmations, not exact physical movement timestamps. Reported dwell comes from the tracker source timestamps and is not full physical-entry-to-alert latency.
- Temporary track IDs changed during some placements. The alert latch still prevented duplicate alerts within the observed windows; IDs are not persistent object identity.
- A continuous empty-zone false-alert test, brief-crossing checks, physical USB reconnect testing, and sensor timing/fusion evidence remain separate work.
