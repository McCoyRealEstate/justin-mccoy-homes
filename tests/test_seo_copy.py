import unittest
from seo_copy import CITY_DESCRIPTIONS, COMMUNITY_DESCRIPTIONS, city_description, community_description, community_buyer_context

class CopyTest(unittest.TestCase):
    def test_reviewed_copy(self):
        self.assertEqual(len(CITY_DESCRIPTIONS),13)
        self.assertEqual(len(COMMUNITY_DESCRIPTIONS),26)
        for rows in (CITY_DESCRIPTIONS,COMMUNITY_DESCRIPTIONS):
            self.assertEqual(len(set(rows.values())),len(rows))
            for slug,value in rows.items():
                self.assertTrue(70<=len(value)<=160,(slug,len(value)))
    def test_future_routes_and_inactive(self):
        self.assertIn('Example City, FL',city_description('example-city','Example City'))
        self.assertIn('Example Community in Example City, FL',community_description('example','Example Community','Example City'))
        inactive=community_description('waterlin','Waterlin','St. Cloud',inactive=True)
        self.assertIn('future availability',inactive)
        self.assertNotIn('schedule a private tour',inactive)

    def test_buyer_context_truthfulness_and_links(self):
        homes=[{'plan':'McCartney','availability':'Move-in ready'},{'plan':'Unknown','availability':'Coming soon'},{'plan':'Sold Plan','availability':'Sold'},{'plan':'A & B','availability':'Coming soon'}]
        active=community_buyer_context('Fixture & Co','Saint Cloud','st-cloud',homes)
        self.assertIn('<h2>About Fixture &amp; Co</h2>',active)
        self.assertIn('Fixture &amp; Co in St. Cloud, Florida.',active)
        self.assertIn('/areas/st-cloud.html',active)
        self.assertIn('A &amp; B, McCartney',active)
        self.assertNotIn('Sold Plan',active)
        self.assertNotIn('Unknown',active)
        retired=community_buyer_context('Fixture','Saint Cloud',None,homes,inactive=True)
        self.assertIn('Looking for alternatives',retired)
        self.assertNotIn('McCartney',retired)
        self.assertIn('href="/areas/"',retired)

if __name__=='__main__': unittest.main()
