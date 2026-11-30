"""Audio level and application-receipt alignment helpers; no recording or I/O."""
import math
import numpy as np


def pcm16_levels(data):
    if not data or len(data) % 2:
        raise ValueError("Expected nonempty little-endian signed 16-bit mono PCM")
    values = np.frombuffer(data, dtype="<i2").astype(np.float32) / 32768.
    dc = float(np.mean(values))
    ac = values - dc
    rms = float(np.sqrt(np.mean(ac * ac)))
    return dict(samples=len(values), rms=rms, dbfs=20 * math.log10(max(rms, 1e-6)),
                dc_offset=dc, peak=float(np.max(np.abs(values))),
                clipped_fraction=float(np.mean(np.abs(values) >= .98)))


def nearest_camera(camera_stamps, audio_end_ns, max_delta_ms=250.):
    if audio_end_ns <= 0 or max_delta_ms <= 0:
        raise ValueError("Positive timestamp and alignment window required")
    if not camera_stamps:
        return dict(aligned=False, camera_stamp_ns=None, delta_ms=None)
    nearest = min(camera_stamps, key=lambda stamp: (abs(stamp-audio_end_ns), stamp > audio_end_ns))
    delta = (audio_end_ns-nearest) / 1e6
    return dict(aligned=abs(delta) <= max_delta_ms, camera_stamp_ns=nearest, delta_ms=delta)
