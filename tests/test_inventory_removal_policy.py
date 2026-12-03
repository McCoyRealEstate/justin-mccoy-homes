import unittest
from inventory_removal_policy import removal_allowed

class InventoryRemovalPolicyTests(unittest.TestCase):
    def test_available_missing_from_both(self):
        for status in ("M", "U"):
            self.assertTrue(removal_allowed(status, sheet_complete=True, brochure_complete=True))

    def test_incomplete_sources(self):
        for sheet, brochure in ((False, False), (True, False), (False, True)):
            self.assertFalse(removal_allowed("M", sheet_complete=sheet, brochure_complete=brochure))

    def test_positive_evidence_prevents_removal(self):
        for field in ("sheet_present", "brochure_present", "community_present"):
            self.assertFalse(removal_allowed("M", sheet_complete=True, brochure_complete=True, **{field: True}))

    def test_coming_soon_absence_is_not_sale(self):
        for status in ("S", "C"):
            self.assertFalse(removal_allowed(status, sheet_complete=True, brochure_complete=True))
            self.assertTrue(removal_allowed(status, listing_statuses=("SOLD",)))

    def test_returning_home_overrides_old_sale(self):
        self.assertFalse(removal_allowed("S", brochure_present=True, listing_statuses=("SOLD",)))

    def test_conflicting_or_unknown_status(self):
        self.assertFalse(removal_allowed("S", listing_statuses=("SOLD", "COMING_SOON")))
        self.assertFalse(removal_allowed("S", listing_statuses=("UNKNOWN",)))

if __name__ == "__main__":
    unittest.main()
