import base64
import io
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from directory_media import directory_photo

class DirectoryMediaTests(unittest.TestCase):
    def test_resize_and_deduplicate(self):
        out=io.BytesIO()
        Image.new('RGB',(1600,800),(25,55,100)).save(out,'PNG')
        raw=out.getvalue()
        source='data:image/png;base64,'+base64.b64encode(raw).decode()
        with tempfile.TemporaryDirectory() as tmp:
            url=directory_photo(tmp,source)
            self.assertEqual(url,directory_photo(tmp,source))
            path=Path(tmp)/url.lstrip('/')
            self.assertTrue(path.exists())
            self.assertLess(path.stat().st_size,len(raw))
            with Image.open(path) as image:
                self.assertEqual(image.size,(960,480))
                self.assertEqual(image.format,'WEBP')
            self.assertEqual(len(list(path.parent.iterdir())),1)

    def test_original_and_remote_fallback(self):
        raw=base64.b64decode('R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7')
        source='data:image/gif;base64,'+base64.b64encode(raw).decode()
        with tempfile.TemporaryDirectory() as tmp:
            url=directory_photo(tmp,source)
            self.assertEqual((Path(tmp)/url.lstrip('/')).read_bytes(),raw)
            for remote in ('https://cdn.lennar.com/example.jpg','data:image/png;base64,invalid!',''):
                self.assertEqual(directory_photo(tmp,remote),remote)

if __name__=='__main__':
    unittest.main()
