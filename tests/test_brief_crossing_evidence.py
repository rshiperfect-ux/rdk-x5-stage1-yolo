import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
from review_brief_crossings import review


def scene(start=3., end=4.):
    rows = []
    for i in range(81):
        now = i/10
        inside = start <= now <= end
        track = dict(inside=True, confirmed=now-start >= .2, dwell_seconds=now-start)
        rows.append(dict(source_stamp_ns=round((100+now)*1e9),
                         tracks=[track] if inside else [], alert_count=0))
    return rows


class BriefEvidenceTests(unittest.TestCase):
    def test_confirmed_short_entry_without_alert_passes(self):
        self.assertEqual(review(scene(), [], 1)['result'], 'pass')

    def test_empty_scene_cannot_pass(self):
        self.assertNotEqual(review(scene(90, 91), [], 1)['result'], 'pass')

    def test_unconfirmed_flash_cannot_pass(self):
        self.assertNotEqual(review(scene(3, 3.1), [], 1)['result'], 'pass')

    def test_too_long_entry_cannot_count_as_short(self):
        self.assertNotEqual(review(scene(3, 5.2), [], 1)['result'], 'pass')

    def test_early_alert_fails(self):
        rows = scene()
        for row in rows[35:]:
            row['alert_count'] = 1
        result = review(rows, [dict(source_stamp_ns=103500000000)], 1)
        self.assertEqual(result['episodes'][0]['result'], 'fail')

    def test_missing_frame_context_cannot_pass(self):
        rows = [r for i, r in enumerate(scene()) if not 32 <= i <= 38]
        self.assertNotEqual(review(rows, [], 1)['result'], 'pass')

    def test_frozen_timestamps_cannot_pass(self):
        rows = scene()
        rows[35]['source_stamp_ns'] = rows[34]['source_stamp_ns']
        self.assertNotEqual(review(rows, [], 1)['result'], 'pass')

    def test_outage_before_entry_cannot_count_as_clear(self):
        rows = [r for i, r in enumerate(scene()) if not 11 <= i <= 29]
        self.assertNotEqual(review(rows, [], 1)['result'], 'pass')

    def test_wrong_number_of_entries_cannot_pass(self):
        self.assertNotEqual(review(scene(), [], 5)['result'], 'pass')


if __name__ == '__main__':
    unittest.main()
