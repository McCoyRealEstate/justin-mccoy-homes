#!/usr/bin/env python3
"""Add nonvisual BreadcrumbList JSON-LD to generated city/community pages.

Runs after the final production page generator, using its canonical sitemap.
No pricing, home offers or unverified availability is represented.
"""
from html import unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

ORIGIN = "https://jus3d.com"
MARKER = "<!-- JUS3D_BREADCRUMB_SCHEMA -->"

class FirstHeading(HTMLParser):
    def __init__(self):
        super().__init__()
        self.inside = False
        self.done = False
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag == "h1" and not self.done:
            self.inside = True

    def handle_endtag(self, tag):
        if tag == "h1" and self.inside:
            self.inside = False
            self.done = True

    def handle_data(self, data):
        if self.inside:
            self.parts.append(data)

def heading(html, fallback):
    parser = FirstHeading()
    parser.feed(html)
    value = " ".join(" ".join(parser.parts).split()).strip()
    return unescape(value) or fallback

def breadcrumb_for(url, html):
    rel = url.removeprefix(ORIGIN)
    if rel.startswith("/areas/"):
        category = ("Browse by City", ORIGIN + "/areas/")
        detail = rel != "/areas/"
    elif rel.startswith("/communities/"):
        category = ("Communities", ORIGIN + "/communities/")
        detail = rel != "/communities/"
    else:
        return None
    nodes = [("Home", ORIGIN + "/"), category]
    if detail:
        fallback = rel.rsplit("/", 1)[-1].removesuffix(".html").replace("-", " ").title()
        label = heading(html, fallback)
        if label.lower().startswith("still interested in "):
            label = label[len("still interested in "):].rstrip(" ?")
        nodes.append((label, url))
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "@id": url + "#breadcrumb",
        "itemListElement": [
            {"@type": "ListItem", "position": i, "name": label, "item": link}
            for i, (label, link) in enumerate(nodes, 1)
        ],
    }

def enhance(root):
    root = Path(root)
    urls = [e.text or "" for e in ET.parse(root / "sitemap.xml").findall(".//{*}loc")]
    count = 0
    for url in dict.fromkeys(urls):
        parsed = urlsplit(url)
        if parsed.scheme != "https" or parsed.netloc != "jus3d.com" or parsed.query or parsed.fragment:
            raise ValueError("Noncanonical sitemap URL: " + url)
        rel = parsed.path.lstrip("/")
        if not (rel.startswith("areas/") or rel.startswith("communities/")):
            continue
        if any(p in (".", "..") for p in rel.split("/")):
            raise ValueError("Unsafe sitemap path: " + url)
        file = root / (rel + "index.html" if rel.endswith("/") else rel)
        html = file.read_text(encoding="utf-8")
        if not re.search(r'<link\b[^>]*rel="canonical"[^>]*href="' + re.escape(url) + r'"', html, re.I):
            raise AssertionError("Missing route canonical: " + url)
        schema = breadcrumb_for(url, html)
        assert schema
        payload = MARKER + '<script type="application/ld+json">' + json.dumps(schema, separators=(",", ":")) + "</script>"
        html = re.sub(re.escape(MARKER) + r'<script type="application/ld\+json">.*?</script>', "", html, flags=re.S)
        if "</head>" not in html:
            raise AssertionError("Missing head closing tag: " + url)
        html = html.replace("</head>", payload + "</head>", 1)
        file.write_text(html, encoding="utf-8")
        count += 1
    if not count:
        raise AssertionError("No city or community pages enhanced")
    print(f"Enhanced {count} city and community pages with nonvisual breadcrumb schema")
    return count

if __name__ == "__main__":
    enhance(sys.argv[1] if len(sys.argv) > 1 else ".")
