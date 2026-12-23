"""The p50/p95 rule: a cold request is not a sample, and a small sample is not a percentile."""
import unittest

from app import observability as obs


class LatencyRule(unittest.TestCase):
    def setUp(self):
        obs._LATENCY["samples"].clear()
        obs._LATENCY["skipped"] = 0

    def test_a_fresh_instance_publishes_no_percentile_and_says_why(self):
        summary = obs.latency_summary()
        self.assertIsNone(summary["p50Ms"])
        self.assertIsNone(summary["p95Ms"])
        self.assertIn("sample too small", summary["reason"])
        self.assertEqual(summary["minSamples"], obs.MIN_LATENCY_SAMPLES)

    def test_the_first_request_is_kept_out_of_the_sample(self):
        obs.record_latency(1007.5)  # the cold request that opens the database connection
        for ms in range(1, 31):
            obs.record_latency(float(ms))
        summary = obs.latency_summary()
        self.assertEqual(summary["samples"], 30)
        self.assertLess(summary["maxMs"], 1000, "the cold request must not be in the sample")

    def test_below_the_minimum_there_is_no_number(self):
        for ms in range(1, 11):  # ten calls: the first is the cold one, so nine samples
            obs.record_latency(float(ms))
        summary = obs.latency_summary()
        self.assertIsNone(summary["p95Ms"])
        self.assertIn("9 of 30", summary["reason"])

    def test_at_the_minimum_the_percentiles_are_real(self):
        for ms in range(1, 32):  # thirty-one calls: the first is the cold one, so thirty samples
            obs.record_latency(float(ms))
        summary = obs.latency_summary()
        self.assertEqual(summary["samples"], 30)
        self.assertIsNotNone(summary["p50Ms"])
        self.assertIsNotNone(summary["p95Ms"])
        self.assertIsNone(summary["reason"])


if __name__ == "__main__":
    unittest.main()
