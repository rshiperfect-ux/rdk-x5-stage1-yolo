# Camera and microphone receipt timing — 2026-11-30

Publication scope: this public edition includes reports, summary tables and eight approved scene stills. Raw CSV/JSON/JSONL, per-frame tracks, timestamps, system/IP logs and development screenshots remain private. Raw filenames mentioned below describe the locally retained experiment records; linked run directories contain public summary pages.

The operator explicitly approved microphone level measurement, with no audio files, speech transcription or raw-audio publication. The webcam microphone captured 16 kHz signed 16-bit mono PCM into memory; only scalar levels and timestamps were published. The existing BPU/CPU vision pipeline continued running concurrently.

## Controlled response

The operator was instructed to keep quiet for approximately ten seconds, then clap three times about three seconds apart, and confirmed completion. Markers record instructions/chat confirmation, not exact physical onset times.

The first ten seconds after the instruction had median AC RMS 0.003978 and maximum 0.006745. Within the instruction-to-confirmation window, three groups exceeded the configured RMS threshold 0.03; group peaks were 0.299834, 0.461033 and 0.386385. The groups began at 22:24:50, 22:24:52 and 22:24:55 Thai time. These are scalar responses consistent with the operator's reported test, not automatic clap classification. Later threshold crossings occurred outside that controlled window and are retained in the evidence.

Across the full recorded metadata interval, six 100 ms blocks contained clipping, with a maximum clipped-sample fraction of 8.4375%. Levels are relative digital amplitudes, not calibrated sound-pressure measurements. No sound-recognition accuracy is claimed.

## Concurrent five-minute run

The benchmark ran for 300.004899 seconds while microphone capture and alignment were active.

| Measurement | Result |
|---|---:|
| Encoded vision outputs | 4,502 |
| Measured output rate | 15.0076 FPS |
| LIVE vision status samples | 300 / 300 |
| BPU forward mean / p95 | 18.929 / 19.393 ms |
| ROS-ingress-to-encoded-output mean / p95 | 123.123 / 126.513 ms |
| Vision alert count | 0 → 0 in the empty zone |
| Audio-level / alignment messages within the same window | 3,000 / 3,000 |
| Missing audio sequence numbers | 0 |
| Alignment messages within configured ±250 ms window | 3,000 / 3,000 |
| Signed audio-receipt minus chosen camera-receipt delta, mean / p95 | 79.921 / 109.710 ms |
| Minimum / maximum receipt delta | 42.537 / 114.934 ms |
| Maximum audio-message receipt gap | 248.485 ms |

The nearest *available* camera ingestion timestamp is selected when an audio level arrives. Audio timestamps mark completion of a 100 ms pipe read; ALSA buffering/scheduling can deliver blocks in bursts. This is an application receipt-time comparison on one board clock. It does **not** prove hardware synchronization, calibrated sensor latency, exact physical event alignment, or acoustic/visual decision fusion. Audio does not change vision alerts. Vision processing timing excludes sensor exposure, raw capture encoding and browser display.

The complete metadata observation lasted 366.878 seconds, with 3,570 audio-level messages, 3,570 alignment messages and 367 vision status samples. All 3,570 alignment messages were within the configured window, and every recorded vision status was LIVE. The initial microphone capture began before the recorder; these counts describe the recorded interval only.

## Shutdown and evidence

After the run, SIGINT stopped the capture node and its owned `arecord` child. Process inspection found neither remaining; the alignment dashboard's `audio_fresh` flag expired to false. Vision remained LIVE around 15 FPS. The read-only alignment/dashboard process remains available on port 8083; it does not open the microphone. The microphone is currently **off**.

The [public sensor-run summary](../evidence/ros2_benchmarks/sensor_timing_20261130_232235/) accompanies the aggregate table. Consent records, scalar metadata, markers, frame/status records, process observations and script snapshots remain private. Current source is included separately in this repository.

Local verification matched all metadata row counts to the summary and confirmed post-stop audio freshness was false. No audio/video recording was created by these tools. Browser screenshots before and after stopping the microphone are retained separately in `evidence/`.
