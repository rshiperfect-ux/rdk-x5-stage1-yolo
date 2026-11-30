# Optional camera/microphone timing prototype

Publication scope: this public edition includes reports, summary tables and eight approved scene stills. Raw CSV/JSON/JSONL, per-frame tracks, timestamps, system/IP logs and development screenshots remain private. Raw filenames mentioned below describe the locally retained experiment records; linked run directories contain public summary pages.

Status: compiled on the RDK X5; six helper tests passed. After explicit operator agreement, the [November 30 hardware test](sensor-timing-2026-11-30.md) measured real scalar sound responses and camera/audio receipt timing alongside five minutes of live vision. Capture was then stopped and verified off. Start a new microphone session only within the operator's agreed scope.

## Data handling

The capture node reads signed 16-bit mono PCM from the USB webcam microphone using the existing ALSA `arecord` program. PCM is handled in process/pipe buffers and a 100 ms analysis block; it is not written to an audio file, put in a ROS message, or uploaded. Published fields contain scalar AC RMS, dBFS, DC offset, clipping fraction, sample rate/count, timestamps, a threshold flag, and `recording: false`. There is no speech recognition or transcription.

The named ALSA target is `plughw:CARD=webcam,DEV=0`, avoiding unstable numeric card indexes. On the November 30 boot, `arecord -l` listed the webcam as card 0 and onboard duplexaudio as card 1. Enumeration is not proof that capture works.

## Runtime roles

| Node / role | Inputs | Output |
|---|---|---|
| `guardian_audio_level` / `capture` | Webcam microphone, requested 16 kHz mono | `/guardian/audio/level`, versioned JSON in `std_msgs/String`, nominal 10 Hz |
| `guardian_sensor_timing` / `align` | Camera CompressedImage headers and audio-level messages | `/guardian/sensor_timing`, versioned JSON in String; LAN dashboard/status on port 8083 |

Camera frames retain their ROS ingestion timestamp. Audio blocks are stamped when their pipe read completes; block start is estimated by subtracting sample count/rate. The alignment node selects the nearest camera ingestion timestamp within a 250 ms window. **This compares application receipt times on the board clock, not hardware sensor synchronization.** ALSA/USB buffering and scheduling remain uncalibrated. The audio threshold is not a semantic sound classifier, and the prototype does not change the existing vision alert decision.

After operator agreement, use separate board terminals with the ROS environment sourced:

```bash
source /opt/ros/humble/setup.bash
cd /home/sunrise/edge_guardian_ros
python3 src/guardian_audio.py align --bind 192.0.2.10 --port 8083
```

```bash
source /opt/ros/humble/setup.bash
cd /home/sunrise/edge_guardian_ros
python3 src/guardian_audio.py capture --device plughw:CARD=webcam,DEV=0
```

Open the board's port-8083 page to observe only level/timing metadata. Stop the capture node with Ctrl+C; it terminates its own `arecord` child. Missing capture causes the dashboard's audio freshness indicator to expire. Capture, scalar response, concurrent timing and clean shutdown were checked in the linked report. Microphone disconnect/reconnect has not been tested.

## Recording metadata and remaining limits

`record_sensor_timing.py --output NEW_DIRECTORY --seconds 600` subscribes only to scalar audio, timing and vision-status topics. It uses explicit field allowlists and writes metadata JSONL, not images or audio. `review_sensor_timing.py DIRECTORY` summarizes that saved metadata. Recording metadata does not start the microphone.

The [implementation status](implementation-status.md) reconciles the actual interfaces with the Stage 2 proposal. Remaining limits include uncalibrated ALSA/USB buffering, no hardware synchronization, no sound classification or decision fusion, and untested microphone reconnect behavior.
