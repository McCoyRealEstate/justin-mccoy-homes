import tempfile
import unittest
from pathlib import Path
from PIL import Image
from install_headshot_favicon import install, validate

class HeadshotFaviconTest(unittest.TestCase):
    def test_all_pages_and_repeat_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'assets').mkdir()
            source=root/'assets/justin-mccoy-headshot.webp'
            Image.new('RGB',(240,300),'blue').save(source)
            before=source.read_bytes()
            for name in ['index.html','communities/new.html','areas/new.html','about/index.html']:
                p=root/name
                p.parent.mkdir(parents=True,exist_ok=True)
                p.write_text('<html><head><link rel="shortcut icon" href="/old.ico"><link rel="apple-touch-icon" href="/old.png"><link rel="stylesheet" href="/style.css"></head><body>unchanged</body></html>')
            (root/'sitemap.xml').write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>https://jus3d.com'+route+'</loc></url>' for route in ['/', '/communities/new.html','/areas/new.html','/about/'])+'</urlset>')
            self.assertEqual(install(root),4)
            self.assertEqual(install(root),4)
            self.assertEqual(validate(root)['sitemap_urls'],4)
            for p in root.rglob('*.html'):
                html=p.read_text()
                self.assertEqual(html.count('rel="icon"'),1)
                self.assertEqual(html.count('rel="apple-touch-icon"'),1)
                self.assertNotIn('/old.',html)
                self.assertIn('/style.css',html)
                self.assertIn('<body>unchanged</body>',html)
            self.assertEqual(source.read_bytes(),before)
            for name,size in [('favicon.png',(192,192)),('apple-touch-icon.png',(180,180))]:
                with Image.open(root/name) as im:
                    self.assertEqual(im.size,size)
            with Image.open(root/'favicon.ico') as im:
                self.assertEqual(im.ico.sizes(),{(16,16),(32,32),(48,48)})
            page=root/'communities/new.html'
            good=page.read_text()
            page.write_text(good.replace('</head>','<link rel="shortcut icon" href="/old.ico"></head>'))
            with self.assertRaisesRegex(AssertionError,'Missing or conflicting'): validate(root)
            page.write_text(good.replace('rel="icon"','rel="stylesheet"'))
            with self.assertRaisesRegex(AssertionError,'Missing or conflicting'): validate(root)
            page.write_text(good)
            page.unlink()
            with self.assertRaisesRegex(AssertionError,'Missing verified favicon'): validate(root)
            page.write_text(good)
            Image.new('RGB',(192,192),'red').save(root/'favicon.png')
            with self.assertRaisesRegex(AssertionError,'Headshot PNG mismatch'): validate(root)
            install(root)
            self.assertEqual(validate(root)['html_pages'],4)
            self.assertEqual(source.read_bytes(),before)
