"""Evidence checks must not pass on status text alone or on a process pause."""
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from observe_camera_recovery import evaluate


def sample(t, present=True, status="LIVE", frames=100, sequence=100, reopens=1, age=.1):
    return dict(elapsed=t, device_present=present,
                raw=dict(sequence=sequence, reopens=reopens, error="", age_seconds=age),
                viewer=dict(status=status, frames=frames, frame_age_seconds=age, error=""))


class RecoveryEvidenceTests(unittest.TestCase):
    def test_process_pause_is_not_physical_unplug(self):
        rows = [sample(0), sample(4, status="STALE"),
                sample(5, frames=101, sequence=101, reopens=2),
                sample(6, frames=102, sequence=102, reopens=2),
                sample(7, frames=103, sequence=103, reopens=2)]
        self.assertFalse(evaluate(rows)["passed"])

    def test_old_live_status_is_not_recovery(self):
        rows = [sample(0), sample(1, present=False, status="STALE"),
                sample(2, reopens=2), sample(3, reopens=2), sample(4, reopens=2)]
        self.assertFalse(evaluate(rows)["passed"])

    def test_advancing_but_stale_frames_are_rejected(self):
        rows = [sample(0), sample(1, present=False, status="STALE"), sample(2, reopens=2)]
        rows += [sample(t, frames=100+t, sequence=100+t, reopens=2, age=3) for t in (3, 4, 5)]
        self.assertFalse(evaluate(rows)["passed"])

    def test_actual_device_cycle_with_fresh_progress(self):
        rows = [sample(0), sample(1, present=False, status="STALE"), sample(2, reopens=2)]
        rows += [sample(t, frames=100+t, sequence=100+t, reopens=2) for t in (3, 4, 5)]
        report = evaluate(rows)
        self.assertTrue(report["passed"])
        self.assertEqual(report["recovery_from_observed_device_return_seconds"], 3)


if __name__ == "__main__":
    unittest.main()
