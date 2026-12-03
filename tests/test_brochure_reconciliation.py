import unittest
from brochure_reconciliation import eligible_new_community, normalize_row, compare_community

class BrochureReconciliationTests(unittest.TestCase):
    def test_empty_community(self):
        self.assertFalse(eligible_new_community([], community_verified=True))
    def test_unverified_community(self):
        self.assertFalse(eligible_new_community([{"homesite":"001","status":"M"}]))
    def test_available_statuses(self):
        for status in ("M","U","S"):
            self.assertTrue(eligible_new_community([{"homesite":"001","status":status}], community_verified=True))
    def test_sold_or_unknown(self):
        for status in ("sold","unknown",None):
            self.assertFalse(eligible_new_community([{"homesite":"001","status":status}], community_verified=True))
    def test_missing_identifier(self):
        self.assertFalse(eligible_new_community([{"status":"M"}], community_verified=True))
    def test_coming_soon_price(self):
        row=normalize_row({"homesite":"M147","html":"BrochureHomesiteTable_comingSoon__vAd9F","text":"M147\n$437,490\n5 bd\nNapali\n738 TUNDRA LOOP"})
        self.assertEqual((row["status"],row["price"]),("S",437490))
    def test_comparison_never_authorizes_removal(self):
        report=compare_community([], [{"homesite":"001","status":"S"}])
        self.assertEqual(report["existing_only_review"],["001"])
        self.assertFalse(report["authorizes_removal"])
    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError):
            compare_community([{"homesite":"001"},{"homesite":"001"}],[])
