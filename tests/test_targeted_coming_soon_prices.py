import unittest,json
from targeted_coming_soon_prices import enrich,update_candidate,OLD_GUARD,NEW_GUARD,row_price,NoAvailability,browser_fetch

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
    def test_exact_tbd_with_unique_homesite_and_plan_can_verify(self):
        d=self.fixture()
        d["h"][0]["a"]="TBD"
        report=enrich(d,lambda *_:[self.row(address="TBD")])
        self.assertEqual(d["h"][0]["brochure_price_verified"],437490)
        self.assertEqual(report["masked"],[])
        self.assertEqual(d["h"][0]["np"],1)

    def test_tbd_rejects_wrong_plan_duplicate_lot_or_mismatched_address(self):
        for mode in ("plan","duplicate","address","placeholder"):
            d=self.fixture()
            d["h"][0]["a"]="TBD"
            row=self.row(address="TBD")
            if mode=="plan":
                row["text"]=row["text"].replace("Napali","Rio")
            elif mode=="duplicate":
                d["h"].append(dict(d["h"][0],lot="1234567M147",s="M"))
            elif mode=="address":
                row=self.row()
            else:
                d["h"][0]["a"]="Address on request"
                row=self.row(address="Address on request")
            enrich(d,lambda *_:[row])
            self.assertNotIn("brochure_price_verified",d["h"][0])

    def test_reviewed_sanctuary_alias_only(self):
        from targeted_coming_soon_prices import route
        c={"id":"sanctuary-at-wellness-ridge2","url":"https://www.lennar.com/new-homes/florida/orlando/clermont/sanctuary-at-wellness-ridge2"}
        self.assertEqual(route(c),"https://www.lennar.com/new-homes/florida/orlando/clermont/sanctuary-at-wellness-ridge/brochure")
        c["url"]=c["url"].replace("clermont","other").replace("sanctuary-at-wellness-ridge2","unrelated")
        with self.assertRaises(ValueError):
            route(c)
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

    def test_same_brochure_navigation_preserves_exact_origin_and_path(self):
        from targeted_coming_soon_prices import same_brochure_route
        url="https://www.lennar.com/new-homes/florida/orlando/groveland/meadow-pointe/brochure"
        for actual in (url,url+"/",url+"#availability",url+"?tab=availability",url+"/?tab=availability#homesites"):
            self.assertTrue(same_brochure_route(actual,url),actual)
        for actual in (url.replace("https:","http:"),url.replace("www.lennar.com","other.example"),url.replace("meadow-pointe","waterstone"),url+"/collection",url.replace("/brochure","")):
            self.assertFalse(same_brochure_route(actual,url),actual)

    def test_no_availability_is_normal_skip_not_removal(self):
        d=self.fixture()
        d["h"][0].update(brochure_price_verified=437490,p=437490)
        def no_availability(*_):
            raise NoAvailability("No visible Availability control or Available Homesites section")
        report=enrich(d,no_availability)
        self.assertEqual(len(report["skipped_no_availability"]),1)
        self.assertEqual(report["errors"],[])
        self.assertEqual(len(report["masked"]),1)
        self.assertEqual(len(d["h"]),2)
        self.assertEqual(d["h"][0]["s"],"S")
        self.assertNotIn("brochure_price_verified",d["h"][0])
        self.assertFalse(report["authorizes_removal"])

class BrochureBrowserFixtures(unittest.TestCase):
    def setUp(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest("Optional browser package unavailable")
        self.pw=sync_playwright().start()
        self.addCleanup(self.pw.stop)
        try:
            self.browser=self.pw.chromium.launch(headless=True)
        except Exception as exc:
            self.skipTest("Optional browser unavailable: "+str(exc)[:120])
        self.addCleanup(self.browser.close)
        self.page=self.browser.new_page()
        self.url="https://www.lennar.com/new-homes/florida/orlando/groveland/meadow-pointe/brochure"

    def serve(self,html):
        self.page.route(self.url,lambda route:route.fulfill(status=200,content_type="text/html",body=html))

    def test_upcoming_without_availability_skips(self):
        self.serve('<h1>Meadow Pointe</h1><button onclick="throw Error(1)">View More</button>')
        with self.assertRaises(NoAvailability):
            browser_fetch(self.page,self.url,"Meadow Pointe")

    def test_open_homesite_table_ignores_unrelated_controls(self):
        self.serve("""<h1>Meadow Pointe</h1><button onclick="document.body.innerHTML=''">Availability</button>
        <section><button onclick="document.body.innerHTML=''">View More</button></section>
        <section><h2>Available Homesites</h2><div class="BrochureHomesiteTable_gridRow__test BrochureHomesiteTable_comingSoon__test"><div class="BrochureHomesiteTable_homesiteNumber__test">M147</div><div>Priced at $437,490</div><div>5 bd</div><div>Napali</div><div>738 Tundra Loop</div></div></section>""")
        rows=browser_fetch(self.page,self.url,"Meadow Pointe")
        self.assertEqual(len(rows),1)
        self.assertEqual(row_price(rows[0])["price"],437490)

    def test_availability_navigation_can_change_fragment_without_changing_community(self):
        self.serve("""<h1>Meadow Pointe</h1>
        <button onclick="history.pushState(null,'','?tab=availability#homesites');document.getElementById('homesites').hidden=false">Availability</button>
        <section id="homesites" hidden><h2>Available Homesites</h2>
        <div class="BrochureHomesiteTable_gridRow__test BrochureHomesiteTable_comingSoon__test"><div class="BrochureHomesiteTable_homesiteNumber__test">M147</div><div>$437,490</div><div>5 bd</div><div>Napali</div><div>738 Tundra Loop</div></div></section>""")
        rows=browser_fetch(self.page,self.url,"Meadow Pointe")
        self.assertEqual([row_price(row)["price"] for row in rows],[437490])

    def test_nested_pagination_reveals_pre_rendered_rows(self):
        self.serve("""<h1>Meadow Pointe</h1><section><h2>Available Homesites</h2>
        <div class="BrochureHomesiteTable_gridRow__test BrochureHomesiteTable_comingSoon__test"><div class="BrochureHomesiteTable_homesiteNumber__test">M147</div><div>$437,490</div><div>5 bd</div><div>Napali</div><div>738 Tundra Loop</div></div>
        <div id="more-row" hidden class="BrochureHomesiteTable_gridRow__test BrochureHomesiteTable_comingSoon__test"><div class="BrochureHomesiteTable_homesiteNumber__test">M148</div><div>$447,490</div><div>5 bd</div><div>Napali</div><div>740 Tundra Loop</div></div>
        <button onclick="document.getElementById('more-row').hidden=false;this.hidden=true"><p>View More</p></button></section>""")
        rows=browser_fetch(self.page,self.url,"Meadow Pointe")
        self.assertEqual([row_price(row)["price"] for row in rows],[437490,447490])

    def test_retry_dismisses_consent_banner_before_clicking(self):
        from targeted_coming_soon_prices import click_control
        self.serve("""<button id="expand" onclick="this.textContent='Expanded'">View More</button>
        <div id="overlay" style="position:fixed;inset:0;background:white;z-index:100"><button id="onetrust-reject-all-handler" onclick="document.getElementById('overlay').remove()">Reject All</button></div>""")
        self.page.goto(self.url)
        self.assertTrue(click_control(self.page,lambda:self.page.locator("#expand")))
        self.assertEqual(self.page.locator("#expand").inner_text(),"Expanded")

    def test_brochure_timeout_retries_with_fresh_page(self):
        from unittest.mock import Mock
        from playwright.sync_api import TimeoutError
        from targeted_coming_soon_prices import fetch_with_retry
        browser=Mock()
        first,second=Mock(),Mock()
        browser.new_page.side_effect=[first,second]
        fetch=Mock(side_effect=[TimeoutError("temporary timeout"),[{"homesite":"1082"}]])
        self.assertEqual(fetch_with_retry(browser,self.url,"Meadow Pointe",fetch),[{"homesite":"1082"}])
        self.assertEqual(fetch.call_count,2)
        self.assertIs(fetch.call_args_list[0].args[0],first)
        self.assertIs(fetch.call_args_list[1].args[0],second)
        first.close.assert_called_once()
        second.close.assert_called_once()

    def test_persistent_timeout_remains_masked_and_no_availability_is_not_retried(self):
        from unittest.mock import Mock
        from playwright.sync_api import TimeoutError
        from targeted_coming_soon_prices import fetch_with_retry
        for error,attempts in ((TimeoutError("persistent timeout"),2),(NoAvailability("no availability"),1),(ValueError("Provider access challenge"),1)):
            browser=Mock()
            fetch=Mock(side_effect=error)
            fixture=TargetedPrices()
            data=fixture.fixture()
            data["h"][0].update(brochure_price_verified=437490,p=437490)
            report=enrich(data,lambda url,name:fetch_with_retry(browser,url,name,fetch))
            self.assertEqual(fetch.call_count,attempts)
            self.assertEqual(len(report["masked"]),1)
            self.assertNotIn("brochure_price_verified",data["h"][0])
            self.assertEqual(data["h"][0]["np"],1)
            self.assertEqual(data["h"][1],fixture.fixture()["h"][1])
            self.assertFalse(report["authorizes_removal"])
