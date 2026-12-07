import base64
import tempfile
import unittest
from pathlib import Path
from bs4 import BeautifulSoup
from optimize_community_media import optimize, externalize
from enhance_search_schema import enhance, MARKER

class CommunityMediaTests(unittest.TestCase):
    def test_exact_bytes_dedup_and_preload(self):
        raw=base64.b64decode('R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7')
        source='data:image/gif;base64,'+base64.b64encode(raw).decode()
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);(root/'communities').mkdir()
            page=root/'communities'/'wellness-ridge.html'
            page.write_text('<!doctype html><html><head><title>Wellness Ridge</title><link rel="canonical" href="https://jus3d.com/communities/wellness-ridge.html"></head><body><img class="community-hero-image" src="'+source+'" alt="Community entrance"><img class="listing-photo" src="'+source+'" loading="lazy" alt="Home photo"><img src="https://cdn.lennar.com/photo.jpg" alt="Remote photo"><img src="data:image/png;base64,invalid!" alt="Unrecognized image"><p>Verified listing $429,990</p></body></html>')
            report=optimize(root)
            self.assertEqual(report[0][1],2)
            doc=BeautifulSoup(page.read_text(),'html.parser')
            hero=doc.select_one('.community-hero-image')
            url=hero['src']
            self.assertEqual((root/url.lstrip('/')).read_bytes(),raw)
            self.assertEqual(doc.select_one('.listing-photo')['src'],url)
            self.assertEqual(doc.select_one('.listing-photo')['loading'],'lazy')
            self.assertEqual(hero['alt'],'Community entrance')
            self.assertEqual(hero['loading'],'eager')
            self.assertEqual(hero['fetchpriority'],'high')
            self.assertEqual(doc.select_one('link[rel="preload"]')['href'],url)
            self.assertEqual(len(list((root/'assets'/'inventory').iterdir())),1)
            self.assertEqual(doc.find_all('img')[2]['src'],'https://cdn.lennar.com/photo.jpg')
            self.assertEqual(doc.find_all('img')[3]['src'],'data:image/png;base64,invalid!')
            self.assertEqual(doc.select_one('p').get_text(),'Verified listing $429,990')
            self.assertEqual(doc.title.get_text(),'Wellness Ridge')
            self.assertIn('<link rel="canonical" href="https://jus3d.com/communities/wellness-ridge.html">',page.read_text())
            first=page.read_bytes()
            optimize(root)
            self.assertEqual(page.read_bytes(),first)
            self.assertEqual(len(BeautifulSoup(page.read_text(),'html.parser').select('link[rel="preload"]')),1)
            (root/'sitemap.xml').write_text('<urlset><url><loc>https://jus3d.com/communities/wellness-ridge.html</loc></url></urlset>')
            self.assertEqual(enhance(root),1)
            self.assertIn(MARKER,page.read_text())
    def test_unmodified_sources(self):
        with tempfile.TemporaryDirectory() as temp:
            for src in ('https://cdn.lennar.com/home.jpg','/assets/inventory/existing.webp','data:image/svg+xml,foo','data:image/jpeg;base64,',''):
                self.assertEqual(externalize(Path(temp),src),src)

if __name__=='__main__':unittest.main()
