import unittest
from orlando_inventory_authority import reconcile,assert_parity,authority_rows

A,B,C="11111111111","22222222222","33333333333"
def row(lot,price=300000,status="MOVE_IN_READY"):
    return dict(lot=lot,url="/new-homes/florida/orlando/city/community/plan/"+lot,status=status,price=price,wasPrice=price+10000)
def snapshot(*rows):
    return dict(complete=True,scope="ORL",total=len(rows),rows=list(rows))
def home(lot,p=400000):
    return dict(lot=lot,p=p,s="M",w=p,brochure_price_verified=p)
class RegionalAuthorityTest(unittest.TestCase):
    def test_exact_set_price_status_and_coming_soon(self):
        s=snapshot(row(A,315000,"COMING_SOON"),row(B,325000,"UNDER_CONSTRUCTION"))
        result=reconcile({"h":[home(A),home(B),home(C)]},s)
        self.assertEqual([x["lot"] for x in result["h"]],[A,B])
        self.assertEqual(result["h"][0]["regional_price_verified"],315000)
        self.assertNotIn("brochure_price_verified",result["h"][0])
        self.assertEqual(result["h"][0]["w"],315000)
        self.assertEqual(result["h"][1]["s"],"U")
        assert_parity(result,s)
    def test_returning_home_current_price(self):
        s=snapshot(row(A),row(C,289000))
        result=reconcile({"h":[home(A),home(C)]},s)
        self.assertEqual(result["h"][1]["p"],289000)
    def test_missing_metadata_never_silently_drops_source_home(self):
        with self.assertRaises(ValueError):reconcile({"h":[home(A)]},snapshot(row(A),row(B)))
    def test_incomplete_duplicate_wrong_market_and_price_rejected(self):
        for s in ({**snapshot(row(A)),"complete":False},{**snapshot(row(A)),"total":2},
                  snapshot(row(A),row(A)),snapshot({**row(A),"url":"/new-homes/florida/space-coast-melbourne/city/community/plan/"+A}),
                  snapshot(row(A,0))):
            with self.assertRaises(ValueError):authority_rows(s)
    def test_same_count_wrong_identity_and_wrong_price_rejected(self):
        s=snapshot(row(A))
        with self.assertRaises(ValueError):assert_parity({"h":[home(B)]},s)
        with self.assertRaises(ValueError):assert_parity({"h":[home(A)]},s)
    def test_formatted_public_price_takes_precedence(self):
        s=snapshot({**row(A,453490,"COMING_SOON"),"formattedPrice":"$448,490"})
        result=reconcile({"h":[home(A)]},s)
        self.assertEqual(result["h"][0]["p"],448490)
        assert_parity(result,s)
    def test_non_numeric_public_price_fails_closed(self):
        s=snapshot({**row(A),"formattedPrice":"Contact us"})
        with self.assertRaises(ValueError):authority_rows(s)
if __name__=="__main__":unittest.main()
