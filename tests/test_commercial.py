import unittest

from fieldkit.commercial import estimate_usage, minimum_plan


class CommercialTests(unittest.TestCase):
    def test_cost_rounds_each_request_to_nearest_second_up(self):
        estimate = estimate_usage(10_000, 18.2, 75)
        self.assertEqual(estimate.billed_seconds_per_request, 19)
        self.assertEqual(estimate.estimated_cost_inr, 1583.33)
        self.assertEqual(estimate.minimum_plan_by_rate_limit, "Pro")

    def test_plan_thresholds(self):
        self.assertEqual(minimum_plan(60), "Starter")
        self.assertEqual(minimum_plan(61), "Pro")
        self.assertEqual(minimum_plan(101), "Business")
        self.assertEqual(minimum_plan(4001), "Enterprise/custom limits")

    def test_negative_usage_is_rejected(self):
        with self.assertRaises(ValueError):
            estimate_usage(-1, 10, 1)


if __name__ == "__main__":
    unittest.main()
