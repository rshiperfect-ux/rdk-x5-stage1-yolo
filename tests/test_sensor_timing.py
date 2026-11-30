import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from sensor_timing import pcm16_levels, nearest_camera


class SensorTimingTests(unittest.TestCase):
    def test_silence_is_finite(self):
        value = pcm16_levels(np.zeros(1600, dtype="<i2").tobytes())
        self.assertEqual(value["rms"], 0)
        self.assertEqual(value["dbfs"], -120)

    def test_dc_offset_is_not_a_sound_level(self):
        value = pcm16_levels(np.full(1600, 16000, dtype="<i2").tobytes())
        self.assertEqual(value["rms"], 0)
        self.assertGreater(value["dc_offset"], .4)

    def test_sine_level_and_clipping(self):
        sine = (.5*32768*np.sin(np.arange(1600)*2*np.pi*1000/16000)).astype("<i2")
        value = pcm16_levels(sine.tobytes())
        self.assertAlmostEqual(value["rms"], .5/np.sqrt(2), places=3)
        self.assertEqual(value["clipped_fraction"], 0)
        clipped = pcm16_levels(np.array([32767, -32768]*800, dtype="<i2").tobytes())
        self.assertEqual(clipped["clipped_fraction"], 1)

    def test_invalid_pcm_rejected(self):
        for data in (b"", b"x"):
            with self.assertRaises(ValueError):
                pcm16_levels(data)

    def test_nearest_uses_same_clock_and_prefers_past_tie(self):
        value = nearest_camera([900_000_000, 1_100_000_000], 1_000_000_000)
        self.assertTrue(value["aligned"])
        self.assertEqual(value["camera_stamp_ns"], 900_000_000)
        self.assertEqual(value["delta_ms"], 100)

    def test_missing_or_old_camera_cannot_align(self):
        self.assertFalse(nearest_camera([], 1_000_000_000)["aligned"])
        self.assertFalse(nearest_camera([1_000_000_000], 2_000_000_000)["aligned"])


if __name__ == "__main__":
    unittest.main()
