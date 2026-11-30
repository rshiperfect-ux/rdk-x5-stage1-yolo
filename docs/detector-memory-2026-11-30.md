# Detector buffer ownership and memory validation — 2026-11-30

Publication scope: this public edition includes reports, summary tables and eight approved scene stills. Raw CSV/JSON/JSONL, per-frame tracks, timestamps, system/IP logs and development screenshots remain private. Raw filenames mentioned below describe the locally retained experiment records; linked run directories contain public summary pages.

## Problem and change

The long-running original detector showed large RSS increases and later partial drops. That behavior alone did not establish a permanent native leak. An isolated regression test confirmed that temporary NumPy owners survived a completed detection call when automatic cyclic GC was disabled. The original pointer construction used NumPy `data_as()` pointers followed by ctypes casts/structure assignment, retaining array owners in ctypes ownership graphs.

The wrapper now fetches each output buffer/scale array once, keeps explicit Python owner lists through all synchronous native postprocessing calls, and passes raw addresses into the native tensor structures. Quantized scale pointers are cast from integer addresses. Temporary arrays can then be released without waiting for another GC cycle. No unknown native allocation is manually freed.

The model, input conversion, quantization settings, confidence threshold, NMS, tracker, and dwell rules are unchanged. The original Stage 1 sample remains unchanged, including its upstream copyright/license notice.

## Isolated comparison

Both implementations processed the same existing phone image on the RDK X5, independently from the live ROS process. A 700 MiB sampled-RSS stop protected the profiling process; it is not an OS allocation limit.

| Measurement | Original wrapper | Explicit owner wrapper |
|---|---:|---:|
| Completed iterations | 250; sampled RSS limit reached | 1,000; requested run complete |
| Initial RSS before first detection | 86.57 MiB | 86.58 MiB |
| RSS at iteration 250 | 706.15 MiB | 104.09 MiB |
| Peak observed RSS | 706.15 MiB | 104.09 MiB |
| RSS at iteration 1,000 | Not run after guard | 104.09 MiB |

The canonical detection digest was identical between both profiles, with one distinct digest per run. A separate comparison of three existing images (clear phone, challenging phone angle, empty scene) also produced exactly matching detection arrays, coordinates, and scores. This is equivalence on those inputs, not a general accuracy evaluation.

The new buffer-lifetime regression test failed on the original wrapper and passed on the patch. It verifies both float and quantized temporary buffers remain valid across a forced collection during native calls, then become releasable immediately after detection. The complete then-existing 19-test suite passed on the board after the patch. Six subsequently added scalar-audio/timing helper tests also passed; no microphone capture was needed for those tests.

## Live validation

After the checks passed, only the ROS launch was restarted to load the wrapper. Raw camera capture continued. Tracker counters reset to zero; earlier trial/benchmark evidence was retained separately.

| Measurement | Patched live run |
|---|---:|
| Duration | 600.005 seconds |
| Encoded output frames | 9,004 |
| Output FPS | 15.007 |
| LIVE status samples | 598 / 598 |
| BPU forward mean / p95 | 18.65 / 18.92 ms |
| ROS-ingress-to-output mean / p95 | 120.39 / 123.67 ms |
| Cumulative alert count | 0 → 0 in the empty scene |
| Detector RSS samples | 61, approximately 10 seconds apart |
| Detector RSS minimum / maximum | 127.789 / 127.789 MiB |

A later point observation of the same detector PID, after more than 2 h 45 min of runtime, showed 129.391 MiB RSS and a LIVE viewer with over 151,000 frames. That is a later observation, not a continuously instrumented multi-hour benchmark. The ten-minute detector-RSS measurements exclude other ROS processes and system page cache; the isolated-process numbers are not directly interchangeable with ROS-process RSS.

## Evidence and remaining limits

The [public memory-run summary](../evidence/ros2_benchmarks/memory_profile_20261130_190508/) links back to these aggregate measurements. Original/patched profiles, equivalence inputs/results, test logs, frame/status/RSS data and process observations are retained privately. Source and the buffer-ownership regression test are included in this repository.

This removes the reproduced buffer-retention behavior and greatly reduces measured RSS in these runs. It does not guarantee indefinite uptime or rule out every SDK/driver allocation issue. The pre-existing model-builder/runtime version warning remains. Timing still excludes sensor exposure, raw capture encoding, and browser display. Optional microphone code was only prepared/tested at this stage; real sensor capture/alignment remains unvalidated until explicitly activated and measured.
