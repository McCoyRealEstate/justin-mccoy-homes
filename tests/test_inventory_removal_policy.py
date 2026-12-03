import unittest
from inventory_removal_policy import removal_allowed, verified_price

class InventoryRemovalPolicyTests(unittest.TestCase):
    def test_complete_brochure_absence(self):
        for status in ("M", "U", "S", "C"):
            self.assertTrue(removal_allowed(status, brochure_complete=True))
    def test_incomplete_brochure_preserves_inventory(self):
        for status in ("M", "U", "S", "C"):
            self.assertFalse(removal_allowed(status))
    def test_present_or_returning_home(self):
        for status in ("M", "U", "S", "C"):
            self.assertFalse(removal_allowed(status, brochure_complete=True, brochure_present=True))
    def test_exact_published_price(self):
        self.assertEqual(verified_price("$437,490", exact_homesite=True, brochure_complete=True), 437490)
    def test_plan_price_or_incomplete_source(self):
        self.assertIsNone(verified_price(437490, brochure_complete=True))
        self.assertIsNone(verified_price(437490, exact_homesite=True))
    def test_unpublished_or_invalid_price(self):
        for value in (None, "", "Contact for Pricing", "NaN", "Infinity", 0, True, 437490.5):
            self.assertIsNone(verified_price(value, exact_homesite=True, brochure_complete=True))

if __name__ == "__main__":
    unittest.main()
