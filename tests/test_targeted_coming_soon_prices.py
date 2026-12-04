import unittest,json
from targeted_coming_soon_prices import enrich,update_candidate,OLD_GUARD,NEW_GUARD,row_price

class TargetedPrices(unittest.TestCase):
    def fixture(self):
        return {"c":[{"id":"meadow-pointe","n":"Meadow Pointe","url":"https://www.lennar.com/new-homes/florida/orlando/groveland/meadow-pointe"},{"id":"other","n":"Other","url":"https://www.lennar.com/new-homes/florida/orlando/groveland/other"}],"h":[{"lot":"2636072M147","cm":"meadow-pointe","a":"738 TUNDRA LOOP","pl":"Napali","s":"S","np":1,"p":462490,"w":462490},{"lot":"active","cm":"other","s":"M","p":400000}]}
    def row(self,price="Priced at $437,490 $472,490",status="comingSoon",address="738 Tundra Loop"):
        return {"homesite":"M147","html":"BrochureHomesiteTable_"+status+"__abc","text":"M147\n"+price+"\n5 bd\nNapali\n"+address}
    def test_only_coming_soon_target_and_public_price(self):
        d=self.fixture()
        called=[]
        def fetch(url,name):
            called.append(url)
            return [self.row()]
        report=enrich(d,fetch)
        self.assertEqual(len(called),1)
        self.assertEqual(d["h"][0]["p"],437490)
        self.assertEqual(d["h"][0]["w"],437490)
        self.assertEqual(d["h"][0]["np"],1)
        self.assertEqual(d["h"][0]["brochure_price_verified"],437490)
        self.assertEqual(report["masked"],[])
        self.assertEqual(d["h"][1],self.fixture()["h"][1])
        self.assertFalse(report["authorizes_removal"])
    def test_missing_or_unverified_prices_remask(self):
        for rows in ([],[self.row("From $437,490")],[self.row(status="underConstruction")],[self.row(address="739 Tundra Loop")],[self.row(),self.row()]):
            d=self.fixture()
            d["h"][0].update(brochure_price_verified=437490,p=437490)
            enrich(d,lambda *_:rows)
            self.assertEqual(d["h"][0]["np"],1)
            self.assertNotIn("brochure_price_verified",d["h"][0])
    def test_failure_nonblocking(self):
        d=self.fixture()
        def fail(*_): raise RuntimeError("blocked")
        report=enrich(d,fail)
        self.assertEqual(len(report["errors"]),1)
        self.assertEqual(d["h"][0]["np"],1)
        self.assertEqual(d["h"][1],self.fixture()["h"][1])
    def test_placeholder_address_stays_masked(self):
        d=self.fixture()
        d["h"][0]["a"]="TBD"
        enrich(d,lambda *_:[self.row(address="TBD")])
        self.assertEqual(d["h"][0]["np"],1)
    def test_runtime_guard_idempotent(self):
        html="const D = "+json.dumps(self.fixture())+";\n"+OLD_GUARD
        updated,_=update_candidate(html,lambda *_:[self.row()])
        self.assertIn(NEW_GUARD,updated)
        again,_=update_candidate(updated,lambda *_:[])
        self.assertEqual(again.count(NEW_GUARD),1)
        self.assertIn('"np":1',again)
        self.assertNotIn('"brochure_price_verified":',again)
        self.assertIn('"np":1',updated)
    def test_unpriced_or_range(self):
        for p in ("Call for pricing","$437,490 - $472,490","From $437,490","$1"):
            self.assertIsNone(row_price(self.row(p)))
