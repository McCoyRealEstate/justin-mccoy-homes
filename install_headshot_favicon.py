from pathlib import Path
import re
import sys
import hashlib
from io import BytesIO
from PIL import Image, ImageOps
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
from xml.etree import ElementTree as ET

ICON_RELS = {'icon','apple-touch-icon','apple-touch-icon-precomposed','mask-icon'}
SOURCE = 'assets/justin-mccoy-headshot.webp'

def icon_version(source_bytes):
    return hashlib.sha256(source_bytes).hexdigest()[:12]

def icon_links(version):
    return [
        {'rel':'icon','type':'image/png','sizes':'192x192','href':f'/favicon.png?v={version}'},
        {'rel':'apple-touch-icon','sizes':'180x180','href':f'/apple-touch-icon.png?v={version}'},
    ]

class IconParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_head = False
        self.icons = []
    def handle_starttag(self, tag, attrs):
        if tag == 'head':
            self.in_head = True
        if self.in_head and tag == 'link':
            attrs = dict(attrs)
            if set((attrs.get('rel') or '').lower().split()) & ICON_RELS:
                self.icons.append(attrs)
    def handle_endtag(self, tag):
        if tag == 'head':
            self.in_head = False

def check_icons(html, version):
    head = re.search(r'<head\b[^>]*>.*?</head\s*>', html, re.I|re.S)
    if not head:
        return False
    parser = IconParser()
    parser.feed(head.group())
    return parser.icons == icon_links(version)

def portrait_image(original):
    return ImageOps.pad(original.convert('RGBA'), (192, 192), method=Image.Resampling.LANCZOS, color=(255,255,255,255))

def verify_images(original, png, touch, ico):
    expected = portrait_image(original)
    assert png.format == 'PNG' and png.size == (192,192) and png.convert('RGBA').tobytes() == expected.tobytes(), 'Headshot PNG mismatch'
    expected_touch = expected.resize((180,180), Image.Resampling.LANCZOS)
    assert touch.format == 'PNG' and touch.size == (180,180) and touch.convert('RGBA').tobytes() == expected_touch.tobytes(), 'Apple touch icon mismatch'
    assert ico.format == 'ICO' and ico.ico.sizes() == {(16,16),(32,32),(48,48)}, 'ICO size mismatch'
    reference = BytesIO()
    expected.save(reference, format='ICO', sizes=[(16,16),(32,32),(48,48)])
    reference.seek(0)
    with Image.open(reference) as expected_ico:
        for size in ico.ico.sizes():
            assert ico.ico.getimage(size).convert('RGBA').tobytes() == expected_ico.ico.getimage(size).convert('RGBA').tobytes(), 'Headshot ICO mismatch: '+str(size)

def validate(root):
    root = Path(root)
    source = root / SOURCE
    version = icon_version(source.read_bytes())
    with Image.open(source) as original, Image.open(root/'favicon.png') as png, Image.open(root/'apple-touch-icon.png') as touch, Image.open(root/'favicon.ico') as ico:
        verify_images(original, png, touch, ico)
    pages = set()
    for page in root.rglob('*.html'):
        html = page.read_text(encoding='utf-8')
        if not re.search(r'</head\s*>',html,re.I):
            continue
        assert check_icons(html,version), ('Missing or conflicting headshot favicon', str(page.relative_to(root)))
        pages.add(page.resolve())
    urls = [e.text or '' for e in ET.parse(root/'sitemap.xml').findall('.//{*}loc')]
    assert urls and len(urls)==len(set(urls)), 'Empty or duplicate sitemap URLs'
    for url in urls:
        u = urlsplit(url)
        assert u.scheme=='https' and u.netloc=='jus3d.com' and not u.query and not u.fragment, ('Invalid sitemap URL',url)
        route = unquote(u.path)
        assert '..' not in route.split('/'), ('Invalid sitemap path',url)
        page = root/(route.lstrip('/') + ('index.html' if route.endswith('/') else ''))
        assert page.resolve() in pages, ('Missing verified favicon for sitemap page',url)
    print(f'HEADSHOT FAVICON VERIFIED: {len(urls)} sitemap URLs; {len(pages)} HTML pages; source {version}')
    return {'sitemap_urls':len(urls),'html_pages':len(pages),'source_version':version}


def install(root):
    root = Path(root)
    source = root / SOURCE
    version = icon_version(source.read_bytes())
    with Image.open(source) as original:
        portrait = portrait_image(original)
        portrait.save(root/'favicon.png')
        portrait.save(root/'favicon.ico', sizes=[(16,16),(32,32),(48,48)])
        portrait.resize((180,180), Image.Resampling.LANCZOS).save(root/'apple-touch-icon.png')
    tags = f'<link rel="icon" type="image/png" sizes="192x192" href="/favicon.png?v={version}"><link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png?v={version}">'
    count = 0
    for page in root.rglob('*.html'):
        html = page.read_text(encoding='utf-8')
        if not re.search(r'</head\s*>',html,re.I):
            continue
        def remove_icon(match):
            tag = match.group()
            rel = re.search(r'\brel\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s>]+))',tag,re.I)
            if rel and set(next(x for x in rel.groups() if x is not None).lower().split()) & ICON_RELS:
                return ''
            return tag
        html = re.sub(r'<link\b[^>]*>',remove_icon,html,flags=re.I)
        html = re.sub(r'</head\s*>',lambda m:tags+m.group(),html,count=1,flags=re.I)
        page.write_text(html,encoding='utf-8')
        count += 1
    print('Headshot favicon installed on',count,'pages')
    return count

if __name__ == '__main__':
    if '--check' in sys.argv[2:]:
        validate(sys.argv[1])
    else:
        install(sys.argv[1])
