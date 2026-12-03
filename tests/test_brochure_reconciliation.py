import unittest
from report_brochure_discrepancies import reconcile
from brochure_reconciliation import classify_missing_table, eligible_new_community, normalize_row, compare_community, match_existing_addresses, review_snapshot

class BrochureReconciliationTests(unittest.TestCase):
    def test_missing_table_keeps_access_challenges_distinct(self):
        body = "www.lennar.com\nPerforming security verification"
        self.assertEqual(classify_missing_table("Bridgewalk", body), "source_access_challenge")

    def test_sold_out_banner_with_active_label_is_a_candidate(self):
        body = "Overview\nHidden Ridge\nActively selling\n•\nSold Out\n187 Puma Loop"
        self.assertEqual(classify_missing_table("Hidden Ridge", body), "sold_out_candidate")
        self.assertFalse(review_snapshot({"classification": "sold_out_candidate",
                                          "availability_rows": []})["verified"])

    def test_collection_label_cannot_classify_community(self):
        body = "Overview\nRidgebrooke\nAbout this community\nClassic Collection\nComing Soon"
        self.assertEqual(classify_missing_table("Ridgebrooke", body), "unresolved_no_table")
    def test_report_keeps_inventory_visible_when_brochure_pages_are_unverified(self):
        data = {
            "c": [{"id": cid} for cid in ("verified", "failed", "missing")],
            "h": [
                {"cm": "verified", "lot": "1001", "a": "1 Main St", "s": "M", "p": 350000},
                {"cm": "failed", "lot": "2001"},
                {"cm": "missing", "lot": "3001"},
            ],
        }
        audit = {"pages": [
            {
                "url": "https://www.lennar.com/verified/brochure",
                "availability_rows": [{
                    "homesite": "001",
                    "html": "BrochureHomesiteTable_moveInReady__abc",
                    "text": "001\n$355,000\n4 bd\nPlan\n1 MAIN ST",
                }],
            },
            {"url": "https://www.lennar.com/failed/brochure", "error": "timeout"},
        ]}
        report, candidates = reconcile(audit, data)
        self.assertEqual(report["inventory_without_verified_brochure"], {
            "failed": ["2001"], "missing": ["3001"],
        })
        self.assertFalse(report["authorizes_removal"])
        self.assertEqual([candidate["lot"] for candidate in candidates], ["1001"])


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

    def test_address_match_preserves_long_id(self):
        result=match_existing_addresses([{"address":"738 TUNDRA LOOP","homesite":"M147","status":"S","price":437490}], [{"a":"738 Tundra Loop","lot":"11151720035"}])
        self.assertEqual(result["matches"][0]["lot"],"11151720035")
        self.assertEqual(result["matches"][0]["price"],437490)
        self.assertFalse(result["authorizes_removal"])
    def test_duplicate_address_rejected(self):
        with self.assertRaises(ValueError):
            match_existing_addresses([], [{"a":"1 Main St"},{"a":"1 MAIN ST"}])
    def test_empty_snapshot_unverified(self):
        self.assertFalse(review_snapshot({"availability_rows":[]})["verified"])
    def test_failed_snapshot_unverified(self):
        self.assertFalse(review_snapshot({"error":"timeout"})["verified"])

    def test_verified_price_overlay(self):
        from brochure_price_overlay import apply_price_overlay
        home={"lot":"2636072M147","s":"S","np":1,"p":1}
        evidence={"lot":"2636072M147","status":"S","price":437490}
        result=apply_price_overlay(home,evidence,snapshot_verified=True)
        self.assertEqual(result["p"],437490)
        self.assertNotIn("np",result)
        self.assertEqual(home["np"],1)
        self.assertEqual(apply_price_overlay(result,None)["np"],1)
    def test_price_overlay_rejects_wrong_lot(self):
        from brochure_price_overlay import apply_price_overlay
        self.assertEqual(apply_price_overlay({"lot":"a","s":"S"},{"lot":"b","status":"S","price":437490},snapshot_verified=True)["np"],1)

    def test_price_changes_without_status_change(self):
        from brochure_price_overlay import apply_price_overlay
        for price in (438490,442490,432490):
            home={"lot":"2636072M147","s":"S","p":437490,"w":472490}
            result=apply_price_overlay(home,{"lot":home["lot"],"status":"S","price":price},snapshot_verified=True)
            self.assertEqual((result["p"],result["s"],result["w"]),(price,"S",price))
    def test_multiple_homes_repriced_independently(self):
        from brochure_price_overlay import apply_price_overlay
        for lot,price in (("a",301000),("b",405000),("c",500000)):
            result=apply_price_overlay({"lot":lot,"s":"S","p":price-1000},{"lot":lot,"status":"S","price":price},snapshot_verified=True)
            self.assertEqual(result["p"],price)
    def test_previous_price_preserved_only_when_published(self):
        from brochure_price_overlay import apply_price_overlay
        home={"lot":"a","s":"S","p":400000,"w":450000}
        evidence={"lot":"a","status":"S","price":405000,"previous_price":440000}
        self.assertEqual(apply_price_overlay(home,evidence,snapshot_verified=True)["w"],440000)
        self.assertEqual(apply_price_overlay(home,evidence,snapshot_verified=False)["np"],1)
    def test_reconciliation_carries_previous_price(self):
        row={"address":"1 Main St","homesite":"001","status":"S","price":405000,"previous_price":440000}
        result=match_existing_addresses([row],[{"a":"1 Main St","lot":"123001"}])
        self.assertEqual(result["matches"][0]["previous_price"],440000)

    def test_active_inventory_repricing(self):
        from brochure_price_overlay import apply_price_overlay
        for status in ("M","U"):
            home={"lot":"a","s":status,"p":400000}
            evidence={"lot":"a","status":status,"price":405000}
            self.assertEqual(apply_price_overlay(home,evidence,snapshot_verified=True)["p"],405000)
            self.assertEqual(apply_price_overlay(home,evidence)["p"],400000)
            self.assertEqual(apply_price_overlay(home,dict(evidence,status="S"),snapshot_verified=True),home)

    def test_unpriced_coming_soon_row(self):
        row=normalize_row({"homesite":"001","html":"BrochureHomesiteTable_comingSoon__vAd9F","text":"001\n4 bd • 2 ba\nDover\n1 Main St"})
        self.assertEqual(row["status"],"S")
        self.assertIsNone(row["price"])
        self.assertTrue(eligible_new_community([row],community_verified=True))

    def test_overlay_rejects_missing_or_blank_lot_identity(self):
        from brochure_price_overlay import apply_price_overlay
        for lot in (None, "", "   ", 123):
            home = {"lot": lot, "s": "S", "np": 1, "p": 400000}
            evidence = {"lot": lot, "status": "S", "price": 405000}
            result = apply_price_overlay(home, evidence, snapshot_verified=True)
            self.assertEqual(result["p"], 400000)
            self.assertEqual(result["np"], 1)
            self.assertNotIn("brochure_price_verified", result)

    def test_overlay_does_not_invent_discount_when_previous_price_is_lower(self):
        from brochure_price_overlay import apply_price_overlay
        home = {"lot": "123001", "s": "S", "p": 400000}
        evidence = {"lot": "123001", "status": "S", "price": 405000, "previous_price": 400000}
        result = apply_price_overlay(home, evidence, snapshot_verified=True)
        self.assertEqual((result["p"], result["w"]), (405000, 405000))


class StructuredCoverageTests(unittest.TestCase):
    route="/new-homes/florida/orlando/kissimmee/example"
    def state(self, lots):
        st={"root":{"__typename":"CommunityType","url":self.route},
            "collection":{"__typename":"CommunityType","url":self.route+"/classic"},
            "plan":{"community":{"__ref":"collection"}}}
        for lot,status in lots.items():
            st[lot]={"__typename":"HomesiteType","lotid":lot,"status":status,"plan":{"__ref":"plan"},"price":999999}
        return st
    def test_three_exact_empty_sources_are_observation_only(self):
        from brochure_reconciliation import corroborate_structured_availability
        result=corroborate_structured_availability(self.state({}),self.state({}),self.state({}),self.route)
        self.assertEqual(result["classification"],"structured_zero_active_observed")
        self.assertFalse(result["authorizes_removal"])
        self.assertFalse(result["public_prices_verified"])
    def test_active_without_table_corroborated_without_price(self):
        from brochure_reconciliation import corroborate_structured_availability
        lots={"001":"MOVE_IN_READY"}
        result=corroborate_structured_availability(self.state({}),self.state(lots),self.state(lots),self.route)
        self.assertEqual(result["active_lots"],lots)
        self.assertNotIn("999999",str(result))
    def test_coming_soon_requires_brochure_payload(self):
        from brochure_reconciliation import corroborate_structured_availability
        lots={"001":"COMING_SOON"}
        self.assertEqual(corroborate_structured_availability(self.state(lots),self.state(lots),self.state({}),self.route)["active_lots"],lots)
        with self.assertRaises(ValueError):
            corroborate_structured_availability(self.state({}),self.state(lots),self.state(lots),self.route)
    def test_disagreement_and_wrong_route_rejected(self):
        from brochure_reconciliation import corroborate_structured_availability
        with self.assertRaises(ValueError):
            corroborate_structured_availability(self.state({"001":"MOVE_IN_READY"}),self.state({}),self.state({}),self.route)
        with self.assertRaises(ValueError):
            corroborate_structured_availability(self.state({}),self.state({}),self.state({}),self.route+"/other")
    def test_structured_review_cannot_generate_price_candidates(self):
        data={"c":[{"id":"example"}],"h":[{"cm":"example","lot":"001","s":"S","np":1,"p":1}]}
        audit={"pages":[{"url":"https://www.lennar.com"+self.route+"/brochure","error":"no table","structured_evidence":{"active_lots":{"001":"COMING_SOON"},"public_prices_verified":False}}]}
        report,candidates=reconcile(audit,data)
        self.assertEqual(candidates,[])
        self.assertEqual(report["inventory_without_verified_brochure"],{"example":["001"]})
        self.assertEqual(report["structured_review_communities"],["example"])
        self.assertFalse(report["authorizes_removal"])


class BrochureRouteTests(unittest.TestCase):
    route="/new-homes/florida/orlando/groveland/hidden-ridge"
    def test_browser_route_and_visible_label_identify_community(self):
        from brochure_reconciliation import resolve_brochure_route
        page={"community":"Hidden Ridge","url":"https://www.lennar.com"+self.route+"/brochure","text":"Overview\nHidden Ridge\nSold Out"}
        self.assertEqual(resolve_brochure_route(page,[]),(self.route,"directory_navigation_and_visible_label"))
    def test_wrong_previous_page_cannot_bind(self):
        from brochure_reconciliation import resolve_brochure_route
        page={"community":"Bridgewalk","url":"https://www.lennar.com"+self.route+"/brochure","text":"Hidden Ridge"}
        with self.assertRaises(ValueError):
            resolve_brochure_route(page,[])
    def test_access_challenge_uses_existing_route_for_review_only(self):
        from brochure_reconciliation import resolve_brochure_route
        route="/new-homes/florida/orlando/st-cloud/bridgewalk"
        page={"community":"Bridgewalk","url":"https://www.lennar.com/new-homes/florida/orlando/brochure","classification":"source_access_challenge"}
        self.assertEqual(resolve_brochure_route(page,[{"n":"Bridgewalk","url":"https://www.lennar.com"+route}]),(route,"existing_official_community_route"))
    def test_collection_only_payload_is_scoped_not_name_matched(self):
        from brochure_reconciliation import corroborate_structured_availability
        state={"collection":{"__typename":"CommunityType","url":self.route+"/estate","name":"Estate Collection"}}
        result=corroborate_structured_availability(state,state,{},self.route)
        self.assertEqual(result["classification"],"structured_zero_active_observed")
        self.assertFalse(result["authorizes_removal"])
    def test_nearby_community_payload_is_rejected(self):
        from brochure_reconciliation import corroborate_structured_availability
        state={"collection":{"__typename":"CommunityType","url":self.route+"2/estate"}}
        with self.assertRaises(ValueError):
            corroborate_structured_availability(state,state,{},self.route)
