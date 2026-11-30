import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from benchmark_live import distribution, percentile


class StatisticsTests(unittest.TestCase):
    def test_percentile_interpolates(self):
        self.assertAlmostEqual(percentile([0., 10., 20., 30.], .95), 28.5)

    def test_single_sample(self):
        self.assertEqual(distribution([7.]), dict(min=7., mean=7., median=7., p95=7., max=7.))

    def test_unsorted_values(self):
        result = distribution([30., 10., 20.])
        self.assertEqual(result["mean"], 20.)
        self.assertEqual(result["median"], 20.)
        self.assertEqual(result["p95"], 29.)
