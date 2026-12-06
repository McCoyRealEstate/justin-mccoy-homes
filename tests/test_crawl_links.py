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
            metrics=audit(p,include_metrics=True)
            self.assertEqual(metrics['https://jus3d.com/']['click_depth'],0)
            self.assertEqual(metrics['https://jus3d.com/areas/']['click_depth'],1)
            self.assertEqual(metrics['https://jus3d.com/areas/test.html']['click_depth'],2)
            self.assertEqual(metrics['https://jus3d.com/areas/test.html']['inbound_linking_pages'],1)
            (p/'index.html').write_text('<a href="/areas/">Cities</a><a href="/areas/test.html">Test</a><a href="/areas/test.html#homes">Duplicate</a><a href="/">Self</a>')
            metrics=audit(p,include_metrics=True)
            self.assertEqual(metrics['https://jus3d.com/areas/test.html']['click_depth'],1)
            self.assertEqual(metrics['https://jus3d.com/areas/test.html']['inbound_linking_pages'],2)
            self.assertEqual(metrics['https://jus3d.com/']['outbound_sitemap_pages'],2)
            self.assertEqual(metrics['https://jus3d.com/']['inbound_linking_pages'],1)
            (p/'index.html').write_text('<a href="/areas/">Cities</a>')
            (p/'areas/index.html').write_text('<a rel="nofollow" href="test.html">Test</a>')
            with self.assertRaises(ValueError):
                audit(p)
