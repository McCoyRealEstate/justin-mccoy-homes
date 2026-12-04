import unittest
from seo_copy import CITY_DESCRIPTIONS, COMMUNITY_DESCRIPTIONS, city_description, community_description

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

if __name__=='__main__': unittest.main()
