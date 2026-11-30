# Short zone entries — 2026-11-30

Publication scope: this public edition includes reports, summary tables and eight approved scene stills. Raw CSV/JSON/JSONL, per-frame tracks, timestamps, system/IP logs and development screenshots remain private. Raw filenames mentioned below describe the locally retained experiment records; linked run directories contain public summary pages.

The operator moved the phone into the fixed camera's central zone and removed it, leaving approximately four seconds between repetitions. The first batch contained five appearances; three further appearances were requested after reviewing their observed durations. All eight appearances and both raw runs are retained. No video or audio was recorded; the microphone remained off.

## Observations

| Batch / appearance | Observed inside span | Confirmed phone frames | New alert | Interpretation |
|---|---:|---:|---|---|
| First / 1 | 2.199 s | 33 | Yes, at tracker dwell 2.063 s | Exceeded dwell threshold; not a short-entry test |
| First / 2 | 1.999 s | 31 | No | Too close to the 2 s boundary for the conservative short-entry criterion |
| First / 3 | 2.198 s | 33 | Yes, at tracker dwell 2.065 s | Exceeded dwell threshold; not a short-entry test |
| First / 4 | 1.532 s | 24 | No | Qualified short entry |
| First / 5 | 1.267 s | 19 | No | Qualified short entry |
| Extra / 1 | 1.131 s | 18 | No | Qualified short entry |
| Extra / 2 | 0.871 s | 13 | No | Qualified short entry |
| Extra / 3 | 1.064 s | 15 | No | Qualified short entry |

“Confirmed phone frames” gives the count of frames containing an inside-phone track in an episode; each episode reached the tracker's confirmation requirement, rather than every frame necessarily being confirmed. The five qualifying entries total 89 inside-phone observations. Their observed spans range from 0.871 to 1.532 seconds. Each had fresh empty context before/after and no new alert. The initial batch's cumulative counter changed 0 → 2 due to its two longer entries; the extra batch stayed 2 → 2.

The complete initial batch is marked `needs_review`, because all five requested movements did not meet the short-duration criterion. The extra batch's three entries pass. Reporting five qualifying short entries across eight actual attempts preserves the longer and boundary cases; it is not a claim that the first batch passed five out of five.

## Evidence criteria

`review_brief_crossings.py` groups observed inside detections separated by at least two seconds of observed absence. A qualifying short entry requires:

- strictly increasing source timestamps, at least three inside-phone frames and a confirmed track;
- an observed span from 0.2 s up to **less than 1.8 s**, and tracker dwell below 2 s;
- at least two seconds of empty context on each side, including boundary frame samples;
- no context frame gap above 300 ms;
- no alert event or counter increment in that context.

The 1.8-second bound gives a conservative margin below the configured two-second threshold. The 1.999-second case is retained as a boundary observation, without being counted among the five qualifying short entries. Maximum context frame gaps among qualified entries were about 70–71 ms. These checks prevent a missing detection, frozen timestamps or a source outage from being scored as a successful short-entry test.

Nine evidence-check regression tests passed on the RDK X5 in 0.014 seconds. Cases include early alerts, empty scenes, unconfirmed flashes, excessive duration, missing frames, a pre-entry outage, frozen timestamps and wrong episode counts. The live tracker/dwell configuration was not changed for this experiment.

Durations are measured between the first and last *detected* inside-phone frames, using preserved ROS ingress stamps. Chat instructions and completion messages are not precise physical motion timestamps. The results apply to this phone, camera angle and lighting; they are not a general detection-accuracy or safety guarantee.

## Public summaries and final state

- [Initial five-appearance summary](../evidence/ros2_benchmarks/brief_crossings_20261130_233652/): aggregates of 2,580 privately retained track messages and two alert events; all five attempt outcomes appear above.
- [Extra three-appearance summary](../evidence/ros2_benchmarks/brief_crossings_extra_20261130_233945/): aggregates of 1,080 privately retained track messages and no alert events. Raw markers, statuses and metadata remain private.

Both metadata collectors were stopped after operator confirmation. Vision remained LIVE/CLEAR at approximately 15 FPS with cumulative alert count 2. No `arecord` process was running.
