import tempfile
import unittest
from pathlib import Path
from install_analytics import install

class AnalyticsInstall(unittest.TestCase):
    def test_generated_routes_and_repeat_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'assets').mkdir()
            (root/'assets/jm-analytics.js').write_text('/* test */')
            paths=['index.html','communities/new-community.html','areas/new-city.html','homes/new-home.html','home-finder/index.html','appointments/index.html','compare/index.html','collections/index.html','realtors/index.html','about/index.html']
            for name in paths+['inventory-source.html','areas/redirect.html']:
                p=root/name
                p.parent.mkdir(parents=True,exist_ok=True)
                p.write_text('<html><head>'+('<meta http-equiv="refresh" content="0;url=/">' if 'redirect' in name else '')+'</head><body>unchanged</body></html>')
            self.assertEqual(install(root),len(paths))
            self.assertEqual(install(root),len(paths))
            for name in paths:
                html=(root/name).read_text()
                self.assertEqual(html.count('/assets/jm-analytics.js?v='),1)
                self.assertIn('<body>unchanged</body>',html)
            for name in ['inventory-source.html','areas/redirect.html']:
                self.assertNotIn('jm-analytics.js',(root/name).read_text())
