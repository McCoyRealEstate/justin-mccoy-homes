import tempfile
import unittest
from pathlib import Path
from PIL import Image
from optimize_portrait_delivery import optimize

class PortraitDeliveryTest(unittest.TestCase):
    def test_final_advisor_image_and_original_preservation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'assets').mkdir()
            original=root/'assets/justin-mccoy-headshot.webp'
            Image.effect_noise((1254,1254),90).convert('RGB').save(original,'WEBP',quality=90)
            before=original.read_bytes()
            src='/assets/justin-mccoy-headshot.webp'
            html='<html><head><meta property="og:image" content="'+src+'"></head><body><img src="'+src+'" width="108" height="108" loading="lazy"><img src="'+src+'" width="600" height="600"></body></html>'
            page=root/'index.html'
            page.write_text(html)
            legacy=root/'inventory-source.html'
            legacy.write_text(html)
            optimize(root)
            updated=page.read_text()
            self.assertIn('src="/assets/justin-mccoy-headshot-320.webp" width="108" height="108"',updated)
            self.assertIn('src="'+src+'" width="600" height="600"',updated)
            self.assertIn('content="'+src+'"',updated)
            self.assertEqual(legacy.read_text(),html)
            self.assertEqual(original.read_bytes(),before)
            with Image.open(root/'assets/justin-mccoy-headshot-320.webp') as small:
                self.assertEqual(small.size,(320,320))
            self.assertLess((root/'assets/justin-mccoy-headshot-320.webp').stat().st_size,len(before))

if __name__=='__main__':
    unittest.main()
