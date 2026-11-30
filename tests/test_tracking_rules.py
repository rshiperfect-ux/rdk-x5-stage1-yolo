import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from tracking_rules import GuardianRules


def phone(box=(35, 30, 65, 70), score=.8, name="cell phone"):
    return dict(name=name, score=score, bbox=list(box))


class TrackingRuleTests(unittest.TestCase):
    def test_identity_and_one_alert_per_dwell(self):
        rules = GuardianRules()
        events = []
        ids = []
        for step in range(31):
            tracks, new_events, state = rules.update([phone()], step / 10, 100, 100)
            ids.append(tracks[0]["id"])
            events.extend(new_events)
        self.assertEqual(set(ids), {1})
        self.assertEqual(len(events), 1)
        self.assertEqual(state, "ALERT")
        self.assertEqual(rules.alert_count, 1)

    def test_background_and_low_confidence_do_not_alert(self):
        rules = GuardianRules()
        for step in range(31):
            tracks, events, state = rules.update(
                [phone(name="cat"), phone(score=.2)], step / 10, 100, 100)
            self.assertEqual((tracks, events, state), ([], [], "CLEAR"))

    def test_missing_detection_resets_dwell_before_identity_expires(self):
        rules = GuardianRules()
        for step in range(16):
            rules.update([phone()], step / 10, 100, 100)
        self.assertEqual(rules.update([], 1.9, 100, 100)[2], "CLEAR")
        tracks, events, _ = rules.update([phone()], 2., 100, 100)
        self.assertEqual(tracks[0]["id"], 1)
        self.assertEqual(tracks[0]["dwell_seconds"], 0.)
        self.assertEqual(events, [])

    def test_expired_track_gets_new_id(self):
        rules = GuardianRules()
        rules.update([phone()], 0., 100, 100)
        tracks, events, state = rules.update([phone()], 3., 100, 100)
        self.assertEqual(tracks[0]["id"], 2)
        self.assertEqual(events, [])
        self.assertEqual(state, "CLEAR")

    def test_short_dropout_does_not_repeat_existing_alert(self):
        rules = GuardianRules()
        for step in range(26):
            rules.update([phone()], step / 10, 100, 100)
        self.assertEqual(rules.alert_count, 1)
        rules.update([], 2.9, 100, 100)
        for step in range(31, 61):
            tracks, events, state = rules.update([phone()], step / 10, 100, 100)
            self.assertEqual(events, [])
        self.assertEqual(tracks[0]["id"], 1)
        self.assertEqual(rules.alert_count, 1)
        self.assertEqual(state, "ALERT")

    def test_leaving_zone_resets_timer_with_same_track(self):
        rules = GuardianRules(zone=(.45, .1, .6, .9))
        for step in range(16):
            rules.update([phone()], step / 10, 100, 100)
        tracks, _, state = rules.update([phone(box=(50, 30, 80, 70))], 1.6, 100, 100)
        self.assertEqual(tracks[0]["id"], 1)
        self.assertFalse(tracks[0]["inside"])
        self.assertEqual(state, "CLEAR")
        tracks, events, _ = rules.update([phone()], 1.7, 100, 100)
        self.assertEqual(tracks[0]["dwell_seconds"], 0.)
        self.assertEqual(events, [])

    def test_detections_cannot_share_track(self):
        rules = GuardianRules()
        first, _, _ = rules.update([phone(), phone(box=(60, 30, 90, 70))], 0., 100, 100)
        second, _, _ = rules.update([phone(), phone(box=(60, 30, 90, 70))], .1, 100, 100)
        self.assertEqual(len({t["id"] for t in second}), 2)
        self.assertEqual([t["id"] for t in first], [t["id"] for t in second])

    def test_non_monotonic_timestamp_rejected(self):
        rules = GuardianRules()
        rules.update([], 5., 100, 100)
        with self.assertRaises(ValueError):
            rules.update([], 4., 100, 100)

    def test_new_track_id_does_not_rearm_occupied_zone(self):
        rules = GuardianRules(expiry=.8)
        for step in range(26):
            rules.update([phone()], step / 10, 100, 100)
        for step in range(26, 38):
            rules.update([], step / 10, 100, 100)
        tracks, events, state = rules.update([phone()], 3.8, 100, 100)
        self.assertEqual(tracks[0]["id"], 2)
        self.assertEqual(state, "HOLD")
        for step in range(39, 65):
            _, events, state = rules.update([phone()], step / 10, 100, 100)
            self.assertEqual(events, [])
        self.assertEqual(rules.alert_count, 1)
        self.assertEqual(state, "ALERT")

    def test_confirmed_empty_zone_rearms_once(self):
        rules = GuardianRules()
        for step in range(26):
            rules.update([phone()], step / 10, 100, 100)
        for step in range(26, 57):
            _, _, state = rules.update([], step / 10, 100, 100)
        self.assertEqual(state, "CLEAR")
        for step in range(57, 90):
            _, _, state = rules.update([phone()], step / 10, 100, 100)
        self.assertEqual(rules.alert_count, 2)
        self.assertEqual(state, "ALERT")

    def test_source_outage_does_not_count_as_empty_observation(self):
        rules = GuardianRules()
        for step in range(26):
            rules.update([phone()], step / 10, 100, 100)
        rules.update([], 2.6, 100, 100)
        _, _, state = rules.update([], 10., 100, 100)
        self.assertEqual(state, "HOLD")
        for step in range(101, 131):
            rules.update([phone()], step / 10, 100, 100)
        self.assertEqual(rules.alert_count, 1)


if __name__ == "__main__":
    unittest.main()
