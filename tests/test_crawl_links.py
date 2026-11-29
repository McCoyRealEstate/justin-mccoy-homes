import tempfile
import unittest
from pathlib import Path
from audit_crawl_links import audit

class CrawlTest(unittest.TestCase):
    def test_reachability(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/'areas').mkdir()
            (p/'sitemap.xml').write_text('<urlset><url><loc>https://jus3d.com/</loc></url><url><loc>https://jus3d.com/areas/</loc></url><url><loc>https://jus3d.com/areas/test.html</loc></url></urlset>')
            (p/'index.html').write_text('<a href="/areas/">Cities</a>')
            (p/'areas/index.html').write_text('<a href="test.html#homes">Test</a>')
            (p/'areas/test.html').write_text('<a href="/">Home</a>')
            self.assertEqual(len(audit(p)),3)
            (p/'areas/index.html').write_text('<a rel="nofollow" href="test.html">Test</a>')
            with self.assertRaises(ValueError):
                audit(p)
