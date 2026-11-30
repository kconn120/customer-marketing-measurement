import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import measure  # noqa: E402


class MeasureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        d = ROOT / "data"
        cls.activity = measure.read_csv(d / "program_activity.csv")
        cls.accounts = measure.read_csv(d / "accounts.csv")
        cls.deals = measure.read_csv(d / "deals.csv")
        cls.l3 = measure.level_3(cls.accounts, cls.deals)

    def test_engaged_renew_more(self):
        groups = dict(self.l3["retention"])
        self.assertGreater(groups["Engaged customers*"]["renewal_rate"],
                           groups["Not engaged anywhere"]["renewal_rate"])

    def test_reference_deals_discount_less(self):
        groups = dict(self.l3["deals"])
        self.assertLess(groups["Reference call in the deal"]["discount"],
                        groups["No reference call"]["discount"])

    def test_influenced_share_is_a_percentage(self):
        share = self.l3["influenced"]["share"]
        self.assertGreaterEqual(share, 0)
        self.assertLessEqual(share, 100)

    def test_report_mentions_correlation(self):
        report = measure.build_report(measure.level_1(self.activity), measure.level_2(self.activity), self.l3)
        self.assertIn("correlations", report)

    def test_drift_detects_decline(self):
        fake = [
            {"quarter": q, "reference_requests": "10", "references_fulfilled": f,
             "avg_reference_cycle_days": "3", "active_advocates": "50", "reviews_collected": "5"}
            for q, f in [("Q1", "9"), ("Q2", "8"), ("Q3", "7")]
        ]
        self.assertTrue(any("Fill rate fell" in d for d in measure.level_2(fake)["drift"]))


if __name__ == "__main__":
    unittest.main()
