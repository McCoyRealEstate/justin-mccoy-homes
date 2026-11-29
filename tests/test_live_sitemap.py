import unittest
from audit_live_sitemap import inspect, ORIGIN

class LiveAuditTest(unittest.TestCase):
    def test_valid_and_invalid_metadata(self):
        url=ORIGIN+'/'
        html='<html><head><title>Home</title><meta name="description" content="Homes"><link rel="canonical" href="'+url+'"><script type="application/ld+json">{"@type":"WebPage"}</script></head></html>'
        self.assertEqual(inspect(url,html,{}),[])
        self.assertIn('Invalid JSON-LD',inspect(url,html.replace('{"@type":"WebPage"}','bad'),{}))
        self.assertIn('Indexing blocked',inspect(url,html,{'X-Robots-Tag':'noindex'}))
        self.assertIn('Canonical mismatch',inspect(url,html.replace(url,url+'other'),{}))
