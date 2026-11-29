import json
from pathlib import Path
import tempfile
import unittest
from xml.etree import ElementTree as ET

from enhance_search_schema import enhance, MARKER

ORIGIN = "https://jus3d.com"

class SearchSchemaTest(unittest.TestCase):
    def test_preserves_design_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            urls = [ORIGIN + "/areas/", ORIGIN + "/areas/st-cloud.html",
                    ORIGIN + "/communities/", ORIGIN + "/communities/hidden-ridge.html"]
            for url in urls:
                rel = url.removeprefix(ORIGIN).lstrip("/")
                file = root / (rel + "index.html" if rel.endswith("/") else rel)
                file.parent.mkdir(parents=True, exist_ok=True)
                label = "Still interested in Hidden Ridge?" if "hidden-ridge" in rel else (
                    "St. Cloud, Florida" if "st-cloud" in rel else "Directory")
                file.write_text('<!doctype html><html><head><title>Example</title>'
                                '<link rel="canonical" href="' + url + '">'
                                '<script type="application/ld+json">{"@type":"WebPage"}</script>'
                                '</head><body><h1>' + label + '</h1>'
                                '<div id="unchanged">Design preserved</div></body></html>')
            sitemap = ET.Element("urlset")
            for url in urls:
                ET.SubElement(ET.SubElement(sitemap, "url"), "loc").text = url
            ET.ElementTree(sitemap).write(root / "sitemap.xml", encoding="unicode")
            self.assertEqual(enhance(root), 4)
            first = {}
            for url in urls:
                rel = url.removeprefix(ORIGIN).lstrip("/")
                file = root / (rel + "index.html" if rel.endswith("/") else rel)
                html = file.read_text()
                self.assertEqual(html.count(MARKER), 1)
                self.assertIn('<div id="unchanged">Design preserved</div>', html)
                self.assertIn('{"@type":"WebPage"}', html)
                block = html.split(MARKER, 1)[1].split("</script>", 1)[0]
                schema = json.loads(block.split(">", 1)[1])
                items = schema["itemListElement"]
                self.assertEqual([x["position"] for x in items], list(range(1, len(items)+1)))
                self.assertEqual(items[-1]["item"], url if rel.split("/")[-1] != "" else ORIGIN + "/"+rel)
                if "hidden-ridge" in rel:
                    self.assertEqual(items[-1]["name"], "Hidden Ridge")
                first[file] = html
            self.assertEqual(enhance(root), 4)
            for file, html in first.items():
                self.assertEqual(file.read_text(), html)

if __name__ == "__main__":
    unittest.main()
