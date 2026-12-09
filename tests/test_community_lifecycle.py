"""Permanent tests for reversible, fail-closed community lifecycle rules."""
import unittest

from community_lifecycle import (
    community_layout, community_source_absent, verified_removed_listing, verified_masterplan_metadata,
)


class CommunityLifecycleTests(unittest.TestCase):
    def test_last_home_sells_and_returns_with_new_price(self):
        active=[{"availability": "Move-in ready", "price": 429490}]
        self.assertEqual(community_layout(active), "active")
        self.assertEqual(community_layout([]), "still_interested")
        returning=[{"availability": "Move-in ready", "price": 399990}]
        self.assertEqual(community_layout(returning), "active")
        self.assertEqual(returning[0]["price"], 399990)
        self.assertEqual(community_layout([]), "still_interested")

    def test_under_construction_and_coming_soon_keep_community_active(self):
        for status in ("Under construction", "Coming soon"):
            self.assertEqual(community_layout([{"availability": status}]), "active")
        self.assertEqual(community_layout([{"availability": "Confirm availability"}]), "still_interested")

    def test_verified_source_absence_and_returning_community(self):
        self.assertTrue(community_source_absent("hidden-ridge", {"waterstone"}, {"waterstone"}))
        self.assertFalse(community_source_absent("hidden-ridge", {"hidden-ridge"}, set()))
        self.assertFalse(community_source_absent("hidden-ridge", set(), {"hidden-ridge"}))

    def test_removed_lot_only_after_direct_listing_and_directory_verification(self):
        absent={"hidden-ridge":True}
        self.assertTrue(verified_removed_listing(
            {"classification":"http_error","http_status":404},"hidden-ridge",absent))
        self.assertTrue(verified_removed_listing(
            {"classification":"http_error","http_status":410},"hidden-ridge",absent))
        self.assertFalse(verified_removed_listing(
            {"classification":"http_error","http_status":404},"hidden-ridge",{}))
        for status in (429,500,502,503,504):
            self.assertFalse(verified_removed_listing(
                {"classification":"http_error","http_status":status},"hidden-ridge",absent))

    def test_temporary_source_outages_never_retire_homes(self):
        absent={"hidden-ridge":True}
        for classification in ("fetch_error","community_check_error","unverified"):
            self.assertFalse(verified_removed_listing(
                {"classification":classification},"hidden-ridge",absent))

    def test_redirect_loop_cannot_be_treated_as_a_confirmed_sale(self):
        # Lennar may repeatedly redirect between a home and its floor plan.
        # Only independent affirmative evidence can update its status.
        item={"classification":"redirect_loop_unverified",
              "error":"Exceeded 30 redirects.","fallback_http_status":200,
              "fallback_community_verified":True,"fallback_matching_homesites":0}
        self.assertFalse(verified_removed_listing(item,"waterlin",{"waterlin":True}))
        self.assertFalse(verified_removed_listing(
            {**item,"fallback_matching_homesites":1},"waterlin",{}))

    def test_explicit_sold_status_must_be_verified_and_not_active(self):
        sold={"classification":"listing_explicitly_sold","http_status":200,
              "matching_homesite_objects":1,"statuses":["SOLD_OUT"]}
        self.assertTrue(verified_removed_listing(sold,"hidden-ridge",{}))
        self.assertFalse(verified_removed_listing({**sold,"statuses":["MOVE_IN_READY"]},
                                                "hidden-ridge",{}))
        self.assertFalse(verified_removed_listing({**sold,"http_status":503},
                                                "hidden-ridge",{}))

    def test_redirected_listing_must_omit_original_lot(self):
        valid={"classification":"lot_not_in_page_data","http_status":200,
               "redirected":True,"matching_homesite_objects":0,
               "final_path_matches_lot":False}
        self.assertFalse(verified_removed_listing(valid,"hidden-ridge",{}))
        absent = {"hidden-ridge": True}
        self.assertTrue(verified_removed_listing(valid,"hidden-ridge",absent))
        self.assertFalse(verified_removed_listing({**valid,"redirected":False},
                                                 "hidden-ridge",absent))
        self.assertFalse(verified_removed_listing({**valid,"matching_homesite_objects":1},
                                                 "hidden-ridge",absent))

    def test_unknown_listing_retained_during_outage(self):
        item={"classification":"absent_from_community_page","http_status":200,
              "matching_homesite_objects":0,"direct_listing_available":False}
        self.assertTrue(verified_removed_listing(item,"hidden-ridge",{}))
        self.assertFalse(verified_removed_listing({**item,"http_status":503},
                                                 "hidden-ridge",{}))


    def test_masterplan_metadata_with_sold_out_heading_and_real_monument(self):
        # Keep the existing standard-library-only community CI compatible.
        from unittest.mock import Mock
        url="https://www.lennar.com/new-homes/florida/orlando/debary/rivington"
        def page(name="Rivington", image="https://cdn.lennar.com/rivington-monument.jpg",
                 alt="Rivington monument"):
            heading=Mock()
            heading.get_text.return_value=name
            soup=Mock()
            soup.find_all.side_effect=lambda tag: [heading] if tag=="h1" else [{"src":image,"alt":alt}] if tag=="img" else []
            return soup
        self.assertEqual(verified_masterplan_metadata(url,page()),
                         ("Rivington","https://cdn.lennar.com/rivington-monument.jpg"))
        for bad in (page(name="Other Community"),
                    page(image="https://evil.example/rivington-monument.jpg"),
                    page(image="https://cdn.lennar.com/rivington-pool.jpg",alt="Rivington pool")):
            self.assertIsNone(verified_masterplan_metadata(url,bad))
        self.assertIsNone(verified_masterplan_metadata(url+"/estate-collection",page()))


if __name__ == "__main__":
    unittest.main()
